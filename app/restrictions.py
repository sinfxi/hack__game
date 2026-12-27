from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from aiogram import Bot
from aiogram.types import ChatPermissions

log = logging.getLogger(__name__)


async def mute_chat_member(bot: Bot | None, chat_id: int | None, user_id: int, minutes: int = 20) -> bool:
    """Restricts only chat messaging for `minutes`; does not kick/ban the user.
    Telegram lifts the restriction automatically at `until_date`."""
    if bot is None or chat_id is None:
        return False
    until = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    try:
        await bot.restrict_chat_member(
            chat_id=chat_id,
            user_id=user_id,
            permissions=ChatPermissions(can_send_messages=False),
            until_date=until,
        )
        return True
    except Exception as exc:
        log.warning("mute failed for user %s in chat %s: %s", user_id, chat_id, exc)
        return False
