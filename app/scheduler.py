from __future__ import annotations

import logging
import random
from datetime import timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select, update

from app.config import settings
from app.db import SessionLocal
from app.game import RESTRICT_LOSSES, RESTRICT_MINUTES
from app.models import Reactor, User
from app.restrictions import mute_chat_member
from app.services import now, recalc_wealth

log = logging.getLogger(__name__)


async def reactor_tick(bot: Bot) -> None:
    """Hourly mining: auto-credit every completed hour for all reactors.
    Also clears expired 20-minute chat restriction timestamps in DB."""
    now_dt = now()
    async with SessionLocal() as session:
        reactors = list((await session.execute(select(Reactor))).scalars().all())
        for r in reactors:
            elapsed = (now_dt - (r.last_collected_at or now_dt)).total_seconds()
            whole_hours = int(elapsed // 3600)
            if whole_hours <= 0:
                continue
            mined = min(whole_hours, 24) * r.output_per_hour  # max 24h catch-up
            r.last_collected_at += timedelta(hours=whole_hours)
            r.total_mined += mined
            user = await session.get(User, r.user_id)
            if user:
                user.bytes_balance += mined
                await recalc_wealth(session, user)
        await session.execute(
            update(User)
            .where(User.chat_restricted_until.is_not(None), User.chat_restricted_until <= now_dt)
            .values(chat_restricted_until=None)
        )
        await session.commit()


async def ambient_threat_tick(bot: Bot) -> None:
    """Higher-level users attract more NPC botnet probes (DM only, no group spam)."""
    side_effects: list[tuple[int, int | None, str, bool]] = []
    async with SessionLocal() as session:
        q = select(User).where(User.level >= 3, User.team.is_not(None)).order_by(User.level.desc()).limit(50)
        users = list((await session.execute(q)).scalars().all())
        for u in users:
            restricted = False
            chance = min(0.20, 0.02 * u.level)  # level 3 ~6%, level 10 ~20%
            if random.random() > chance:
                continue
            defense = u.firewall_level * 4 + (u.shield_pct // 10)
            roll = random.randint(1, 100)
            if roll > defense + 25:
                loss = min(u.bytes_balance, 20 + u.level * 5)
                if loss <= 0:
                    continue
                u.bytes_balance -= loss
                await recalc_wealth(session, u)
                u.consecutive_losses += 1
                restricted = u.consecutive_losses >= RESTRICT_LOSSES
                if restricted:
                    u.consecutive_losses = 0
                    u.chat_restricted_until = now() + timedelta(minutes=RESTRICT_MINUTES)
                msg = f"⚠️ Botnet probe روی IP شما | -{loss}B | Firewall رو تقویت کن."
                if restricted:
                    msg += " 🚫 20 باخت پیاپی: 20min mute."
            else:
                u.consecutive_losses = 0
                u.score += 2
                msg = "🛡️ Botnet probe بلاک شد | +2 score | Firewall پایدار."
            side_effects.append((u.tg_id, u.last_group_id, msg, restricted))
        await session.commit()

    for uid, group_id, msg, restricted in side_effects:
        if restricted:
            await mute_chat_member(bot, group_id, uid, RESTRICT_MINUTES)
        try:
            await bot.send_message(uid, msg)
        except Exception as exc:
            log.debug("ambient DM skipped for %s: %s", uid, exc)


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone=settings.tz)
    scheduler.add_job(reactor_tick, "interval", hours=1, args=[bot], id="reactor_tick", replace_existing=True)
    scheduler.add_job(ambient_threat_tick, "interval", minutes=15, args=[bot], id="ambient_threat", replace_existing=True)
    return scheduler
