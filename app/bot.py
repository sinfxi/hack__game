from __future__ import annotations

import asyncio
import html
import logging
import platform
import urllib.request
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatType
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import func, select

from app.config import get_web_base_url, settings
from app.db import SessionLocal
from app.game import MAX_SERVER_LEVEL, METHODS, SHOP_ITEMS, server_spec
from app.models import AttackLog, Team, User, UserServer
from app.restrictions import mute_chat_member
from app.security import make_panel_token
from app.servers_catalog import CATALOG_TIERS, MAX_CATALOG_TIER, SERVER_CATALOG
from app.services import (
    build_server,
    buy_item,
    catalog_view,
    collect_reactor,
    cool_server,
    dashboard_data,
    find_user_by_username,
    get_or_create_user,
    get_user_servers,
    perform_attack,
    police_block,
    recalc_wealth,
    scan_target,
    select_server,
    set_team,
    touch_group_member,
    transfer_bytes,
    upgrade_part,
    upgrade_reactor,
    upgrade_server,
    use_cooler,
)

log = logging.getLogger(__name__)
router = Router()


def team_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🧑‍💻 Hacker", callback_data="team:hacker"),
        InlineKeyboardButton(text="🚓 Police", callback_data="team:police"),
    ]])


def _display_name(m: Message) -> str:
    u = m.from_user
    if not u:
        return "agent"
    name = (u.full_name or u.username or "agent").strip()
    return name[:64]


async def _target_user(session, raw: str, m: Message):
    """Resolve @username, numeric ID, or the author of the replied-to message."""
    text = (raw or "").strip()
    if text.startswith("@") or text.isdigit():
        return await find_user_by_username(session, text)
    if m.reply_to_message and m.reply_to_message.from_user:
        return await session.get(User, m.reply_to_message.from_user.id)
    return None


@router.message(CommandStart())
async def cmd_start(m: Message):
    if not m.from_user:
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            user.last_group_id = m.chat.id
            await touch_group_member(session, m.chat.id, user.tg_id)
        await session.commit()
        has_team = user.team is not None
    if has_team:
        await m.answer("⚡ Cyber Arena آماده.\n/panel پنل | /servers سرورها | /status وضعیت | /shop فروشگاه", reply_markup=None)
    else:
        await m.answer("⚡ Cyber Arena\nتیمتو انتخاب کن:", reply_markup=team_kb())


@router.callback_query(F.data.startswith("team:"))
async def cb_team(cb: CallbackQuery):
    if not cb.from_user or not cb.data:
        return
    team_val = cb.data.split(":", 1)[1]
    team = Team.hacker if team_val == "hacker" else Team.police
    async with SessionLocal() as session:
        user = await get_or_create_user(session, cb.from_user.id, cb.from_user.username, cb.from_user.full_name[:64])
        await set_team(session, user, team)
        await session.commit()
    role = "Hacker 🧑‍💻" if team == Team.hacker else "Police 🚓"
    await cb.message.edit_text(f"✅ تیم ثبت شد: {role}\n/panel | /scan @user | /shop")  # type: ignore[union-attr]
    await cb.answer()


@router.message(Command("panel"))
async def cmd_panel(m: Message):
    if not m.from_user:
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            user.last_group_id = m.chat.id
            await touch_group_member(session, m.chat.id, user.tg_id)
        await session.commit()
    token = make_panel_token(m.from_user.id)
    url = f"{get_web_base_url().rstrip('/')}/p/{token}"
    text = f"🖥️ Panel: {url}\n(خصوصی؛ لینک رو فوروارد نکن)"
    if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            await m.bot.send_message(m.from_user.id, text)  # type: ignore[union-attr]
            await m.reply("📩 لینک پنل خصوصی تو PV ارسال شد.")
        except Exception:
            await m.reply("⛔ PV بسته‌ست. اول به ربات پیام بده بعد /panel.")
    else:
        await m.answer(text)


@router.message(Command("status"))
async def cmd_status(m: Message):
    if not m.from_user:
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            user.last_group_id = m.chat.id
            await touch_group_member(session, m.chat.id, user.tg_id)
        wealth = await recalc_wealth(session, user)
        active = await get_user_servers(session, user.tg_id)
        await session.commit()
        team = user.team.value if user.team else "-"
        spec = server_spec(user.active_server_code)
    await m.answer(
        f"👤 @{m.from_user.username or user.tg_id} | {team}\n"
        f"Lv:{user.level} XP:{user.xp} | 💰{user.bytes_balance}B | 🏆{user.score} | Wealth:{wealth}\n"
        f"🖥️ {spec.name_fa} | 🛡️Shield:{user.shield_pct}% | FW:{user.firewall_level} | 🔥Heat:{user.heat}%"
    )


@router.message(Command("shop"))
async def cmd_shop(m: Message):
    lines = ["🛒 Shop (/buy <code>)"]
    for code, (label, price, _, _) in SHOP_ITEMS.items():
        lines.append(f"- {code}: {label} | {price}B")
    lines.append("Payload: " + "/".join(METHODS))
    lines.append("سرورها: /servers | /catalog <tier>")
    await m.answer("\n".join(lines))


@router.message(Command("buy"))
async def cmd_buy(m: Message, command: CommandObject):
    if not m.from_user:
        return
    code = (command.args or "").strip().lower()
    if not code:
        await m.answer("Usage: /buy <code> (see /shop)")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        res = await buy_item(session, user, code)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("cool"))
async def cmd_cool(m: Message):
    if not m.from_user:
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        res = await use_cooler(session, user)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("shield"))
async def cmd_shield(m: Message, command: CommandObject):
    if not m.from_user:
        return
    arg = (command.args or "").strip().lower()
    if arg in {"off", "0"}:
        pct = 0
    elif arg in {"10", "50", "80"}:
        pct = int(arg)
    else:
        await m.answer("Usage: /shield 10|50|80|off")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        if pct == 0:
            user.shield_pct = 0
            msg = "🛡️ Shield خاموش شد."
        else:
            res = await buy_item(session, user, f"shield{pct}")
            msg = res.message
        await session.commit()
    await m.answer(msg)


@router.message(Command("scan"))
async def cmd_scan(m: Message, command: CommandObject):
    if not m.from_user:
        return
    arg = (command.args or "").strip()
    if not arg and not (m.reply_to_message and m.reply_to_message.from_user):
        await m.answer("Usage: /scan @username | numeric ID | reply to user")
        return
    async with SessionLocal() as session:
        actor = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            actor.last_group_id = m.chat.id
            await touch_group_member(session, m.chat.id, actor.tg_id)
        target = await _target_user(session, arg, m)
        if not target:
            await session.commit()
            await m.answer("⛔ هدف پیدا نشد (باید /start زده باشه).")
            return
        text = await scan_target(session, target)
        await session.commit()
    await m.answer(text)


def _parse_target_and_method(args: str | None) -> tuple[str | None, str | None, str | None]:
    if not args:
        return None, None, None
    parts = args.split()
    if len(parts) == 1:
        return parts[0], "infil", None
    server_code = parts[2].lower() if len(parts) > 2 else None
    return parts[0], parts[1].lower(), server_code


@router.message(Command("hack"))
async def cmd_hack(m: Message, command: CommandObject, bot: Bot):
    if not m.from_user:
        return
    raw = (command.args or "").strip()
    parts = raw.split()
    has_reply = bool(m.reply_to_message and m.reply_to_message.from_user)
    if has_reply and parts and parts[0].lower() in METHODS:
        target_arg, method, server_code = None, parts[0].lower(), (parts[1].lower() if len(parts) > 1 else None)
    else:
        target_arg, method, server_code = _parse_target_and_method(raw)
    if not target_arg and not has_reply:
        await m.answer("Usage: /hack @user|ID <phone|infil|ddos|trojan|ransom|spark> [server_code]\nیا روی پیام هدف ریپلای کن و /hack <method> بزن.")
        return
    if target_arg and not (target_arg.startswith("@") or target_arg.isdigit()):
        await m.answer("Usage: /hack @user|ID <method> [server_code]")
        return
    method = (method or "infil").lower()
    async with SessionLocal() as session:
        attacker = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
            attacker.last_group_id = m.chat.id
            await touch_group_member(session, m.chat.id, attacker.tg_id)
        target = await _target_user(session, target_arg or "", m)
        if not target or target.tg_id == attacker.tg_id:
            await session.commit()
            await m.answer("⛔ هدف پیدا نشد (باید /start زده باشه)." if not target else "⛔ حمله به خودت ممنوع است.")
            return
        res = await perform_attack(session, attacker, target, method, server_code=server_code)
        defender_id = target.tg_id
        await session.commit()

    await m.answer(res.message)

    # enforce 20-min restriction in group (not kick/ban) after commit
    if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        if res.restricted:
            ok = await mute_chat_member(bot, m.chat.id, m.from_user.id)
            if ok:
                await m.answer("🚫 20 باخت پیاپی → 20 دقیقه mute در چت گروه.")
        if res.defender_restricted:
            ok = await mute_chat_member(bot, m.chat.id, defender_id)
            if ok:
                await m.answer(f"🚫 @{defender_id} 20 باخت پیاپی → 20 دقیقه mute در چت گروه.")


@router.message(Command("block"))
async def cmd_block(m: Message, command: CommandObject):
    if not m.from_user:
        return
    arg = (command.args or "").strip()
    if not arg and not (m.reply_to_message and m.reply_to_message.from_user):
        await m.answer("Usage (Police): /block @hacker|ID (or reply to hacker)")
        return
    async with SessionLocal() as session:
        officer = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        suspect = await _target_user(session, arg, m)
        if not suspect:
            await session.commit()
            await m.answer("⛔ هدف پیدا نشد.")
            return
        res = await police_block(session, officer, suspect)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("send"))
async def cmd_send(m: Message, command: CommandObject):
    parts = (command.args or "").split()
    has_reply = bool(m.reply_to_message and m.reply_to_message.from_user)
    if not m.from_user or len(parts) not in (1, 2):
        await m.answer("Usage: /send @user|ID <amount> (or reply: /send <amount>)")
        return
    target_raw = parts[0] if len(parts) == 2 else ""
    amount_raw = parts[1] if len(parts) == 2 else parts[0]
    if not target_raw and not has_reply:
        await m.answer("Usage: /send @user|ID <amount> (or reply: /send <amount>)")
        return
    try:
        amount = int(amount_raw)
    except ValueError:
        await m.answer("⛔ مقدار عددی نامعتبر.")
        return
    async with SessionLocal() as session:
        sender = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        receiver = await _target_user(session, target_raw, m)
        if not receiver:
            await session.commit()
            await m.answer("⛔ کاربر مقصد پیدا نشد.")
            return
        res = await transfer_bytes(session, sender, receiver, amount)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("reactor"))
async def cmd_reactor(m: Message, command: CommandObject):
    if not m.from_user:
        return
    arg = (command.args or "").strip().lower()
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        if arg == "collect":
            res = await collect_reactor(session, user)
        elif arg == "upgrade":
            res = await upgrade_reactor(session, user)
        else:
            data = await dashboard_data(session, user.tg_id)
            r = data["reactor"]
            await session.commit()
            await m.answer(f"⚛️ Reactor Lv{r.level} | {r.output_per_hour}B/h | pending:{data['pending_mine']}B\n/reactor collect | /reactor upgrade")
            return
        await session.commit()
    await m.answer(res.message)


@router.message(Command("upgrade"))
async def cmd_upgrade(m: Message, command: CommandObject):
    if not m.from_user:
        return
    part = (command.args or "").strip().lower()
    if not part:
        await m.answer("Usage: /upgrade <cpu|cooler|network|storage|firewall|tracker>")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))  # type: ignore[union-attr]
        res = await upgrade_part(session, user, part)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("servers"))
@router.message(Command("server"))
async def cmd_servers(m: Message, command: CommandObject):
    """فهرست سرورهای مالکیت‌شده یا کاتالوگ جهانی بر اساس Tier."""
    if not m.from_user:
        return
    arg = (command.args or "").strip().lower()
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        owned = await get_user_servers(session, user.tg_id)
        if arg.isdigit() and int(arg) in CATALOG_TIERS:
            tier = int(arg)
            specs = [s for s in SERVER_CATALOG.values() if s.tier == tier]
            lines = [f"🌐 Catalog Tier {tier} ({len(specs)} سرور) | /build <code>"]
            for s in sorted(specs, key=lambda x: x.cost_bytes):
                req = f" | نیاز: {s.requires}" if s.requires else ""
                lines.append(f"- {s.code} | {s.name_fa} | {s.cost_bytes}B | Lv{s.req_level}+ | {s.req_hacks}h{req}")
            await session.commit()
            await m.answer("\n".join(lines[:40]))
            return
        view = await catalog_view(session, user)
        await session.commit()
    lines = [
        f"🖥️ Fleet ({len(owned)}/{len(SERVER_CATALOG)}) | Active: {server_spec(user.active_server_code).name_fa}",
    ]
    shown = owned[:12]
    for srv in shown:
        spec = server_spec(srv.code)
        mark = "▶" if srv.code == user.active_server_code else " "
        lines.append(f"{mark}{spec.code} | {spec.name_fa} Lv{srv.level} | 🔥{srv.heat}%")
    if len(owned) > len(shown):
        lines.append(f"… و {len(owned) - len(shown)} سرور دیگر (فهرست کامل: /panel)")
    lines.append(f"── Catalog ( tiers 1..{MAX_CATALOG_TIER} ) ──")
    for tier in CATALOG_TIERS:
        cnt = sum(1 for v in view if v["spec"].tier == tier)
        unlocked = sum(1 for v in view if v["spec"].tier == tier and not v["locked"])
        lines.append(f"T{tier}: {unlocked}/{cnt} قابل ساخت | /catalog {tier}")
    lines.append("/build <code> | /use <code> | /upserver [code] | /coolserver [code]")
    await m.answer("\n".join(lines))


@router.message(Command("catalog"))
async def cmd_catalog(m: Message, command: CommandObject):
    if not m.from_user:
        return
    arg = (command.args or "").strip()
    command.args = arg
    await cmd_servers(m, command)


@router.message(Command("build"))
async def cmd_build(m: Message, command: CommandObject):
    if not m.from_user:
        return
    code = (command.args or "").strip().lower()
    if not code:
        await m.answer("Usage: /build <code> (see /servers | /catalog <tier>)")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        res = await build_server(session, user, code)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("use"))
async def cmd_use(m: Message, command: CommandObject):
    if not m.from_user:
        return
    code = (command.args or "").strip().lower()
    if not code:
        await m.answer("Usage: /use <code> (see /servers)")
        return
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        res = await select_server(session, user, code)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("upserver"))
async def cmd_upserver(m: Message, command: CommandObject):
    if not m.from_user:
        return
    code = (command.args or "").strip().lower() or None
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        res = await upgrade_server(session, user, code)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("coolserver"))
async def cmd_coolserver(m: Message, command: CommandObject):
    if not m.from_user:
        return
    code = (command.args or "").strip().lower() or None
    async with SessionLocal() as session:
        user = await get_or_create_user(session, m.from_user.id, m.from_user.username, _display_name(m))
        res = await cool_server(session, user, code)
        await session.commit()
    await m.answer(res.message)


@router.message(Command("help"))
async def cmd_help(m: Message):
    await m.answer(
        "⚡ Cyber Arena Commands\n"
        "/start /panel /status /shop /buy <code>\n"
        "/hack @user|ID <phone|infil|ddos|trojan|ransom|spark> [server_code]\n"
        "      (یا روی پیام هدف ریپلای کن و /hack <method> بزن)\n"
        "/block @hacker (پلیس) | /scan @user\n"
        "/shield <10|50|80|off> /cool\n"
        "/send @user <bytes>\n"
        "/upgrade <cpu|cooler|network|storage|firewall|tracker>\n"
        "/reactor collect|upgrade\n"
        f"/servers | /catalog <1-{MAX_CATALOG_TIER}> | /build <code> | /use <code>\n"
        "/upserver [code] | /coolserver [code]"
    )


@router.error()
async def on_error(event, exception):  
    log.exception("Update failed (%s): %s", type(event).__name__, exception)


def _http_status(url: str) -> str:
    try:
        with urllib.request.urlopen(url, timeout=3) as resp:
            return f"HTTP {resp.status}"
    except Exception as exc:
        return f"ERR {type(exc).__name__}: {str(exc)[:80]}"


@router.message(Command("debug"))
async def cmd_debug(m: Message, bot: Bot):
    """Owner-only health report: bot, tunnel, group rights, DB. Never prints tokens."""
    if not m.from_user or settings.owner_tg_id is None or m.from_user.id != settings.owner_tg_id:
        return
    me = await bot.get_me()
    base = get_web_base_url()
    local_status, panel_status = await asyncio.gather(
        asyncio.to_thread(_http_status, f"http://127.0.0.1:{settings.port}/health"),
        asyncio.to_thread(_http_status, f"{base.rstrip('/')}/health"),
    )
    admin_txt = "-"
    if m.chat.type in (ChatType.GROUP, ChatType.SUPERGROUP):
        try:
            member = await bot.get_chat_member(m.chat.id, me.id)
            admin_txt = f"admin={member.status}, restrict={bool(getattr(member, 'can_restrict_members', False))}"
        except Exception as exc:
            admin_txt = f"ERR {type(exc).__name__}"
    async with SessionLocal() as session:
        users = int((await session.execute(select(func.count()).select_from(User))).scalar_one() or 0)
        attacks = int((await session.execute(select(func.count()).select_from(AttackLog))).scalar_one() or 0)
        servers = int((await session.execute(select(func.count()).select_from(UserServer))).scalar_one() or 0)
    log_path = Path("cloudflared.log")
    tunnel_txt = "no cloudflared.log"
    if log_path.exists():
        import re
        matches = re.findall(r"https://[a-z0-9-]+\.trycloudflare\.com", log_path.read_text(encoding="utf-8", errors="ignore"))
        tunnel_txt = matches[-1] if matches else "no URL in log"
    lines = [
        "🩺 Cyber Arena Debug",
        f"Bot: @{me.username} | Python {platform.python_version()}",
        f"WEB_BASE_URL: {base}",
        f"Local health: {local_status} | Tunnel health: {panel_status}",
        f"Tunnel log URL: {tunnel_txt}",
        f"Group rights: {admin_txt}",
        f"DB: users={users}, attacks={attacks}, user_servers={servers}",
    ]
    await m.answer(html.escape("\n".join(lines)))


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(router)
    return dp
