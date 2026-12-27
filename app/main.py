from __future__ import annotations

import asyncio
import logging

import uvicorn
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramConflictError, TelegramNetworkError
from sqlalchemy import inspect, text

from app import web
from app.bot import build_dispatcher
from app.config import settings
from app.db import Base, engine
from app.scheduler import reactor_tick, setup_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
log = logging.getLogger("cyber_arena")


async def on_startup() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Idempotent backfill for databases created before the server-fleet feature
        for table, column, ddl in (
            ("users", "active_server_code", "ALTER TABLE users ADD COLUMN active_server_code VARCHAR(48) DEFAULT 'home_pc'"),
            ("attack_logs", "server_code", "ALTER TABLE attack_logs ADD COLUMN server_code VARCHAR(48) DEFAULT 'home_pc'"),
        ):
            cols = await conn.run_sync(
                lambda sync_conn, t=table: {c["name"] for c in inspect(sync_conn).get_columns(t)}
            )
            if column not in cols:
                await conn.execute(text(ddl))
    if settings.database_url.startswith("sqlite"):
        await asyncio.to_thread(_configure_sqlite)


def _configure_sqlite() -> None:
    """Enable WAL and busy timeout outside of a transaction (SQLite forbids WAL inside one)."""
    import sqlite3

    path = settings.database_url.split("///", 1)[-1]
    con = sqlite3.connect(path, timeout=30, isolation_level=None)
    try:
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA busy_timeout=30000")
    except Exception as exc:
        log.warning("SQLite tuning skipped: %s", exc)
    finally:
        con.close()


async def run_bot() -> None:
    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    web.app.state.bot = bot
    dp = build_dispatcher()
    try:
        await reactor_tick(bot)  # catch up missed hourly mining / expired restrictions
    except Exception:
        log.exception("Startup reactor_tick failed; continuing")
    scheduler = setup_scheduler(bot)
    scheduler.start()
    delay = 5
    try:
        while True:
            try:
                log.info("Bot polling started")
                await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
                delay = 5
            except TelegramConflictError:
                log.error("ANOTHER BOT INSTANCE is polling with the same token. Close the other window or /revoke in @BotFather; retry in 15s.")
                await asyncio.sleep(15)
            except TelegramNetworkError as exc:
                log.warning("Telegram network error: %s | retry in %ss", exc, delay)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Polling crashed; retry in %ss", delay)
                await asyncio.sleep(delay)
                delay = min(delay * 2, 60)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


async def run_web() -> None:
    config = uvicorn.Config(web.app, host=settings.host, port=settings.port, log_level="info", reload=False)
    server = uvicorn.Server(config)
    await server.serve()


async def main() -> None:
    await on_startup()
    # run bot + web panel together
    await asyncio.gather(run_bot(), run_web())


if __name__ == "__main__":
    asyncio.run(main())
