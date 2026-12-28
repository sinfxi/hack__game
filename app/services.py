from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.game import (
    AttackResult,
    MAX_HEAT,
    MAX_SERVER_LEVEL,
    RESTRICT_MINUTES,
    SHOP_ITEMS,
    apply_xp,
    clamp,
    part_upgrade_cost,
    part_upgrade_hacks,
    reactor_output,
    reactor_upgrade_cost,
    reactor_upgrade_hacks,
    resolve_attack,
    server_requirements,
    server_spec,
    server_upgrade_cost,
    server_upgrade_hacks,
    xp_needed,
)
from app.models import (
    AttackLog,
    GroupMember,
    InventoryItem,
    PoliceAction,
    Reactor,
    ServerParts,
    Team,
    User,
    UserServer,
)
from app.servers_catalog import CATALOG_TIERS, MAX_CATALOG_TIER, SERVER_CATALOG


def now() -> datetime:
    """Naive UTC datetime (consistent with SQLite and PostgreSQL)."""
    return datetime.utcnow()


@dataclass
class BuyResult:
    ok: bool
    message: str


async def get_or_create_user(session: AsyncSession, tg_id: int, username: str | None, display_name: str) -> User:
    user = await session.get(User, tg_id)
    if user:
        changed = False
        if username and user.username != username.lower():
            user.username = username.lower()
            changed = True
        if display_name and user.display_name != display_name:
            user.display_name = display_name[:128]
            changed = True
        user.last_seen = now()
        if changed:
            await session.flush()
        await ensure_home_server(session, tg_id)
        return user
    user = User(
        tg_id=tg_id,
        username=username.lower() if username else None,
        display_name=display_name[:128] or "agent",
        last_seen=now(),
        active_server_code="home_pc",
    )
    session.add(user)
    session.add(ServerParts(user_id=tg_id))
    session.add(Reactor(user_id=tg_id, last_collected_at=now(), output_per_hour=reactor_output(1)))
    session.add(UserServer(user_id=tg_id, code="home_pc", level=1, heat=0))
    await session.flush()
    return user


async def set_team(session: AsyncSession, user: User, team: Team) -> None:
    user.team = team
    user.last_seen = now()
    await session.flush()


async def touch_group_member(session: AsyncSession, group_id: int, user_id: int) -> None:
    q = select(GroupMember).where(GroupMember.group_id == group_id, GroupMember.user_id == user_id)
    gm = (await session.execute(q)).scalar_one_or_none()
    if gm:
        gm.last_seen = now()
        gm.is_active = True
    else:
        session.add(GroupMember(group_id=group_id, user_id=user_id, last_seen=now(), is_active=True))
    await session.flush()


async def find_user_by_username(session: AsyncSession, username: str) -> User | None:
    """Accepts @username, username, or numeric Telegram ID."""
    u = username.lower().lstrip("@").strip()
    if u.isdigit():
        return await session.get(User, int(u))
    q = select(User).where(User.username == u)
    return (await session.execute(q)).scalar_one_or_none()


async def get_parts(session: AsyncSession, user_id: int) -> ServerParts:
    parts = await session.get(ServerParts, user_id)
    if not parts:
        parts = ServerParts(user_id=user_id)
        session.add(parts)
        await session.flush()
    return parts


async def get_reactor(session: AsyncSession, user_id: int) -> Reactor:
    r = await session.get(Reactor, user_id)
    if not r:
        r = Reactor(user_id=user_id, last_collected_at=now(), output_per_hour=reactor_output(1))
        session.add(r)
        await session.flush()
    return r


async def ensure_inventory(session: AsyncSession, user_id: int, item_code: str) -> InventoryItem:
    q = select(InventoryItem).where(InventoryItem.user_id == user_id, InventoryItem.item_code == item_code)
    item = (await session.execute(q)).scalar_one_or_none()
    if not item:
        item = InventoryItem(user_id=user_id, item_code=item_code, qty=0)
        session.add(item)
        await session.flush()
    return item


# ---------------------------------------------------------------------------
# Server fleet (کاتالوگ جهانی سرورها)
# ---------------------------------------------------------------------------

async def ensure_home_server(session: AsyncSession, user_id: int) -> UserServer:
    q = select(UserServer).where(UserServer.user_id == user_id, UserServer.code == "home_pc")
    srv = (await session.execute(q)).scalar_one_or_none()
    if not srv:
        srv = UserServer(user_id=user_id, code="home_pc", level=1, heat=0)
        session.add(srv)
        await session.flush()
    return srv


async def get_user_servers(session: AsyncSession, user_id: int) -> list[UserServer]:
    await ensure_home_server(session, user_id)
    q = select(UserServer).where(UserServer.user_id == user_id).order_by(UserServer.code)
    return list((await session.execute(q)).scalars().all())


async def get_active_server(session: AsyncSession, user: User, code: str | None = None) -> UserServer:
    """Resolve `code` (or the user's active server) without changing the active server."""
    servers = await get_user_servers(session, user.tg_id)
    by_code = {s.code: s for s in servers}
    return by_code.get(code or user.active_server_code) or by_code["home_pc"]


async def owned_server_codes(session: AsyncSession, user_id: int) -> set[str]:
    return {s.code for s in await get_user_servers(session, user_id)}


async def sync_user_heat(user: User, server: UserServer) -> None:
    """آینه‌سازی Heat سرور فعال در فیلدکاربری برای سازگاری با پنل/وضعیت."""
    user.heat = server.heat


async def build_server(session: AsyncSession, user: User, code: str) -> BuyResult:
    """خرید/ساخت یک سرور از کاتالوگ جهانی (بایت + Level + هک موفق + پیش‌نیاز)."""
    code = code.lower().strip()
    spec = SERVER_CATALOG.get(code)
    if not spec:
        return BuyResult(False, "⛔ سرور ناشناخته. /servers برای لیست کامل")
    owned = await owned_server_codes(session, user.tg_id)
    if spec.code in owned:
        return BuyResult(False, f"⛔ {spec.name_fa} را داری. /use {spec.code}")
    hacks = await successful_hack_count(session, user.tg_id)
    reasons = server_requirements(spec, user.level, hacks, owned)
    if reasons:
        return BuyResult(False, f"⛔ {spec.name_fa} قفل است: {', '.join(reasons)}")
    if user.bytes_balance < spec.cost_bytes:
        return BuyResult(False, f"⛔ بایت کافی نیست: {spec.cost_bytes}B لازم است.")

    user.bytes_balance -= spec.cost_bytes
    srv = UserServer(user_id=user.tg_id, code=spec.code, level=1, heat=0)
    session.add(srv)
    user.active_server_code = spec.code
    user.heat = 0
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(
        True,
        f"🖥️ {spec.name_fa} [{spec.label}] ساخته/خریداری شد | -{spec.cost_bytes}B | "
        f"Power +{spec.power} | Loot x{spec.loot_mult:.2f} | Active ✅",
    )


async def select_server(session: AsyncSession, user: User, code: str) -> BuyResult:
    code = code.lower().strip()
    spec = SERVER_CATALOG.get(code)
    if not spec:
        return BuyResult(False, "⛔ سرور ناشناخته. /servers")
    servers = await get_user_servers(session, user.tg_id)
    chosen = next((s for s in servers if s.code == code), None)
    if not chosen:
        return BuyResult(False, f"⛔ {spec.name_fa} رو نداری. /build {code}")
    user.active_server_code = chosen.code
    user.heat = chosen.heat
    await session.flush()
    status = "🔥 داغ" if chosen.heat >= MAX_HEAT else "آماده"
    return BuyResult(True, f"🎯 Active: {spec.name_fa} Lv{chosen.level} | Heat {chosen.heat}% ({status})")


async def upgrade_server(session: AsyncSession, user: User, code: str | None = None) -> BuyResult:
    srv = await get_active_server(session, user, code)
    spec = server_spec(srv.code)
    if srv.level >= MAX_SERVER_LEVEL:
        return BuyResult(False, f"⛔ {spec.name_fa} حداکثر Lv{MAX_SERVER_LEVEL} است.")
    cost = server_upgrade_cost(spec, srv.level)
    hacks_needed = server_upgrade_hacks(spec, srv.level)
    hacks = await successful_hack_count(session, user.tg_id)
    if hacks < hacks_needed:
        return BuyResult(False, f"⛔ هک موفق کافی نیست: {hacks_needed} لازم، {hacks} داری.")
    if user.bytes_balance < cost:
        return BuyResult(False, f"⛔ بایت کافی نیست: {cost}B لازم است.")
    user.bytes_balance -= cost
    srv.level += 1
    srv.heat = max(0, srv.heat - 10)
    await sync_user_heat(user, srv)
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(True, f"⬆️ {spec.name_fa} → Lv{srv.level} | -{cost}B | Power+ / Defense+ / Loot+")


async def cool_server(session: AsyncSession, user: User, code: str | None = None) -> BuyResult:
    srv = await get_active_server(session, user, code)
    inv = await ensure_inventory(session, user.tg_id, "cooler")
    if inv.qty <= 0:
        price = SHOP_ITEMS["cooler"][1]
        if user.bytes_balance >= price:
            user.bytes_balance -= price
            inv.qty += 1
        else:
            return BuyResult(False, f"⛔ خنک‌کننده نداری. /buy cooler ({price}B)")
    inv.qty -= 1
    before = srv.heat
    srv.heat = max(0, srv.heat - 40)
    await sync_user_heat(user, srv)
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(
        True,
        f"❄️ {server_spec(srv.code).name_fa}: Heat {before}%→{srv.heat}% | Coolant:{inv.qty}",
    )


async def catalog_view(session: AsyncSession, user: User) -> list[dict]:
    owned = await owned_server_codes(session, user.tg_id)
    hacks = await successful_hack_count(session, user.tg_id)
    out: list[dict] = []
    for spec in sorted(SERVER_CATALOG.values(), key=lambda s: (s.tier, s.cost_bytes)):
        reasons = server_requirements(spec, user.level, hacks, owned if spec.code not in owned else set())
        out.append({
            "spec": spec,
            "owned": spec.code in owned,
            "locked": bool(reasons),
            "reason": ", ".join(reasons),
        })
    return out


# ---------------------------------------------------------------------------
# خرید، خنک‌سازی، انتقال
# ---------------------------------------------------------------------------

async def buy_item(session: AsyncSession, user: User, code: str) -> BuyResult:
    code = code.lower().strip()
    if code not in SHOP_ITEMS:
        return BuyResult(False, "⛔ آیتم نامعتبر. /shop")
    label, price, kind, value = SHOP_ITEMS[code]
    if user.bytes_balance < price:
        return BuyResult(False, f"⛔ بایت کافی نیست. نیاز: {price}B")

    user.bytes_balance -= price
    if kind == "shield":
        user.shield_pct = int(value)
        await recalc_wealth(session, user)
        return BuyResult(True, f"🛡️ {label} فعال شد ({value}%).")

    inv = await ensure_inventory(session, user.tg_id, str(value))
    inv.qty += 1
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(True, f"🛒 {label} خریدی. موجودی: {inv.qty}")


async def use_cooler(session: AsyncSession, user: User) -> BuyResult:
    return await cool_server(session, user)


async def transfer_bytes(session: AsyncSession, sender: User, receiver: User, amount: int) -> BuyResult:
    if amount <= 0:
        return BuyResult(False, "⛔ مقدار نامعتبر.")
    if sender.tg_id == receiver.tg_id:
        return BuyResult(False, "⛔ انتقال به خود ممنوع.")
    if sender.bytes_balance < amount:
        return BuyResult(False, "⛔ بایت کافی نیست.")
    sender.bytes_balance -= amount
    receiver.bytes_balance += amount
    await recalc_wealth(session, sender)
    await recalc_wealth(session, receiver)
    await session.flush()
    return BuyResult(True, f"💸 {amount}B منتقل شد به @{receiver.username or receiver.tg_id}.")


async def perform_attack(
    session: AsyncSession,
    attacker: User,
    defender: User,
    method: str,
    server_code: str | None = None,
) -> AttackResult:
    atk_srv = await get_active_server(session, attacker, server_code)
    def_srv = await get_active_server(session, defender)
    a_parts = await get_parts(session, attacker.tg_id)
    d_parts = await get_parts(session, defender.tg_id)
    mal = await ensure_inventory(session, attacker.tg_id, "malware")
    exp = await ensure_inventory(session, attacker.tg_id, "exploit")
    has_malware = mal.qty > 0
    has_exploit = exp.qty > 0

    result = resolve_attack(
        attacker, defender, method,
        attacker_parts=a_parts,
        defender_parts=d_parts,
        has_malware=has_malware,
        has_exploit=has_exploit,
        attacker_server_code=atk_srv.code,
        attacker_server_level=atk_srv.level,
        attacker_heat=atk_srv.heat,
        defender_server_code=def_srv.code,
        defender_server_level=def_srv.level,
    )
    if not result.ok:
        if result.restricted:
            attacker.chat_restricted_until = now() + timedelta(minutes=RESTRICT_MINUTES)
            await session.flush()
        return result

    if has_malware:
        mal.qty -= 1
    if has_exploit:
        exp.qty -= 1

    atk_srv.heat = min(MAX_HEAT, atk_srv.heat + result.heat_delta)
    atk_srv.total_attacks += 1
    atk_srv.last_used_at = now()
    await sync_user_heat(attacker, atk_srv)
    def_srv.last_used_at = now()

    attacker.bytes_balance = max(0, attacker.bytes_balance + result.bytes_delta)
    attacker.score = max(0, attacker.score + (5 if result.success else -1))
    # failed attacks also earn the small XP recorded in attack_logs (previously lost)
    if result.ok and not result.success:
        apply_xp(attacker, result.xp_delta)
    await recalc_wealth(session, attacker)

    session.add(AttackLog(
        attacker_id=attacker.tg_id,
        defender_id=defender.tg_id,
        method=method.lower(),
        server_code=atk_srv.code,
        success=result.success,
        bytes_delta=result.bytes_delta,
        xp_delta=result.xp_delta,
        note=result.message[:255],
        created_at=now(),
    ))

    until = now() + timedelta(minutes=RESTRICT_MINUTES)
    if result.restricted:
        attacker.chat_restricted_until = until
    if result.defender_restricted:
        defender.chat_restricted_until = until
    await session.flush()
    return result


async def police_block(session: AsyncSession, officer: User, suspect: User) -> BuyResult:
    """Police actively intercepts a hacker's server for 10 minutes."""
    if officer.team != Team.police:
        return BuyResult(False, "⛔ فقط پلیس می‌تونه بلاک کنه.")
    if suspect.team != Team.hacker:
        return BuyResult(False, "⛔ هدف، هکر نیست.")
    if suspect.blocked_until and suspect.blocked_until > now():
        return BuyResult(False, "⛔ هدف قبلاً بلاک شده.")
    cost = 120
    if officer.bytes_balance < cost:
        return BuyResult(False, f"⛔ بایت کافی نیست. نیاز: {cost}B")

    parts = await get_parts(session, officer.tg_id)
    prob = clamp(0.45 + parts.tracker * 0.04 + officer.level * 0.02 - suspect.level * 0.02, 0.15, 0.90)
    officer.bytes_balance -= cost
    success = random.random() < prob

    if success:
        suspect.blocked_until = now() + timedelta(minutes=10)
        bounty = 60
        officer.bytes_balance += bounty
        officer.score += 8
        apply_xp(officer, 12)
        note = f"🚓 @{suspect.username or suspect.tg_id} تا 10 دقیقه بلاک شد (+{bounty}B)."
    else:
        officer.score = max(0, officer.score - 1)
        suspect.score += 3
        note = "🚓 تلاش بلاک ناموفق | suspect فرار کرد."

    await recalc_wealth(session, officer)
    session.add(PoliceAction(officer_id=officer.tg_id, suspect_id=suspect.tg_id, success=success, note=note, created_at=now()))
    await session.flush()
    return BuyResult(True, note)


async def successful_hack_count(session: AsyncSession, user_id: int) -> int:
    q = select(func.count()).select_from(AttackLog).where(AttackLog.attacker_id == user_id, AttackLog.success.is_(True))
    return int((await session.execute(q)).scalar_one() or 0)


async def upgrade_part(session: AsyncSession, user: User, part: str) -> BuyResult:
    part = part.lower().strip()
    parts = await get_parts(session, user.tg_id)
    allowed = {"cpu", "cooler", "network", "storage", "firewall", "tracker"}
    if part not in allowed:
        return BuyResult(False, "⛔ part: cpu|cooler|network|storage|firewall|tracker")
    current = int(getattr(parts, part))
    if current >= 10:
        return BuyResult(False, "⛔ حداکثر لول قطعه 10.")
    cost = part_upgrade_cost(part, current)
    hacks_needed = part_upgrade_hacks(part, current)
    hacks = await successful_hack_count(session, user.tg_id)
    if hacks < hacks_needed:
        return BuyResult(False, f"⛔ هک موفق کافی نیست. نیاز: {hacks_needed} (دارید: {hacks})")
    if user.bytes_balance < cost:
        return BuyResult(False, f"⛔ بایت کافی نیست. نیاز: {cost}B")
    user.bytes_balance -= cost
    setattr(parts, part, current + 1)
    if part == "firewall":
        user.firewall_level = current + 1
    if part == "cooler":
        srv = await get_active_server(session, user)
        srv.heat = max(0, srv.heat - 5)
        await sync_user_heat(user, srv)
    user.server_level = max(1, (parts.cpu + parts.cooler + parts.network + parts.storage + parts.firewall + parts.tracker) // 6)
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(True, f"🔧 {part} ارتقا شد → Lv{current + 1} | -{cost}B")


async def collect_reactor(session: AsyncSession, user: User) -> BuyResult:
    r = await get_reactor(session, user.tg_id)
    elapsed = (now() - (r.last_collected_at or now())).total_seconds()
    whole_hours = int(elapsed // 3600)
    if whole_hours < 1:
        return BuyResult(False, f"⏳ استخراج بعدی حدود {int(3600 - elapsed)}s دیگر.")
    mined = min(whole_hours, 24) * r.output_per_hour
    r.last_collected_at += timedelta(hours=whole_hours)
    r.total_mined += mined
    user.bytes_balance += mined
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(True, f"⚛️ Reactor: +{mined}B | rate {r.output_per_hour}B/h")


async def recalc_wealth(session: AsyncSession, user: User) -> int:
    parts = await get_parts(session, user.tg_id)
    reactor = await get_reactor(session, user.tg_id)
    inv_q = select(func.coalesce(func.sum(InventoryItem.qty * 120), 0)).where(InventoryItem.user_id == user.tg_id)
    inv_value = int((await session.execute(inv_q)).scalar_one() or 0)
    asset_value = sum(int(getattr(parts, p)) for p in ("cpu", "cooler", "network", "storage", "firewall", "tracker")) * 80
    asset_value += reactor.level * 300 + inv_value
    for srv in await get_user_servers(session, user.tg_id):
        asset_value += server_spec(srv.code).cost_bytes // 10 * srv.level
    user.wealth = user.bytes_balance + asset_value
    await session.flush()
    return user.wealth


async def upgrade_reactor(session: AsyncSession, user: User) -> BuyResult:
    r = await get_reactor(session, user.tg_id)
    hacks = await successful_hack_count(session, user.tg_id)
    needed_hacks = reactor_upgrade_hacks(r.level)
    cost = reactor_upgrade_cost(r.level)
    if hacks < needed_hacks:
        return BuyResult(False, f"⛔ هک موفق کافی نیست. نیاز: {needed_hacks}")
    if user.bytes_balance < cost:
        return BuyResult(False, f"⛔ بایت کافی نیست. نیاز: {cost}B")
    user.bytes_balance -= cost
    r.level += 1
    r.output_per_hour = reactor_output(r.level)
    await recalc_wealth(session, user)
    await session.flush()
    return BuyResult(True, f"⚛️ Reactor Lv{r.level} | {r.output_per_hour}B/h | -{cost}B")


async def scan_target(session: AsyncSession, target: User) -> str:
    parts = await get_parts(session, target.tg_id)
    srv = await get_active_server(session, target)
    spec = server_spec(srv.code)
    team = target.team.value if target.team else "none"
    online = "online" if target.last_seen and (now() - target.last_seen).total_seconds() < 300 else "offline"
    return (
        f"🔎 Scan @{target.username or target.tg_id}\n"
        f"ID:{target.tg_id} | Team:{team} | Lv:{target.level}\n"
        f"Server:{spec.name_fa} Lv{srv.level} | Shield:{target.shield_pct}% | FW:{parts.firewall} | {online}"
    )


async def dashboard_data(session: AsyncSession, user_id: int) -> dict:
    user = await session.get(User, user_id)
    if not user:
        return {}
    parts = await get_parts(session, user_id)
    reactor = await get_reactor(session, user_id)
    hacks = await successful_hack_count(session, user_id)
    servers = await get_user_servers(session, user_id)
    active = await get_active_server(session, user)
    catalog = await catalog_view(session, user)

    q = (
        select(AttackLog)
        .where(AttackLog.attacker_id == user_id, AttackLog.success.is_(True))
        .order_by(AttackLog.created_at.desc())
        .limit(20)
    )
    history = list((await session.execute(q)).scalars().all())

    members = []
    if user.last_group_id:
        q2 = (
            select(User, GroupMember.last_seen)
            .join(GroupMember, GroupMember.user_id == User.tg_id)
            .where(GroupMember.group_id == user.last_group_id)
            .order_by(User.level.desc(), User.score.desc())
            .limit(100)
        )
        rows = (await session.execute(q2)).all()
        for u, ls in rows:
            last_seen = ls or u.last_seen
            online = bool(last_seen and (now() - last_seen).total_seconds() < 300)
            members.append(
                {
                    "tg_id": u.tg_id,
                    "username": u.username,
                    "display_name": u.display_name,
                    "level": u.level,
                    "team": u.team.value if u.team else None,
                    "online": online,
                    "last_seen": last_seen.isoformat() if last_seen else None,
                }
            )

    elapsed = (now() - (reactor.last_collected_at or now())).total_seconds()
    pending = min(int(elapsed // 3600) * reactor.output_per_hour, reactor.output_per_hour * 24)
    wealth = await recalc_wealth(session, user)

    return {
        "user": user,
        "wealth": wealth,
        "parts": parts,
        "reactor": reactor,
        "hacks": hacks,
        "history": history,
        "members": members,
        "servers": [
            {"instance": s, "spec": server_spec(s.code), "active": s.code == active.code}
            for s in servers
        ],
        "active_server": active,
        "active_spec": server_spec(active.code),
        "catalog": catalog,
        "catalog_total": len(SERVER_CATALOG),
        "catalog_tiers": CATALOG_TIERS,
        "catalog_max_tier": MAX_CATALOG_TIER,
        "pending_mine": max(0, pending),
        "live_cycle_mine": min(int((elapsed / 3600.0) * reactor.output_per_hour), reactor.output_per_hour),
        "seconds_to_payout": max(0, int(3600 - elapsed)),
        "now": now(),
    }
