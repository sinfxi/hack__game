from __future__ import annotations

import asyncio
import json
import platform
import re
import socket
import sys
import urllib.error
import urllib.request
from pathlib import Path

from sqlalchemy import text

from app.config import get_web_base_url, settings
from app.db import engine

lines: list[str] = []


def say(value: str = "") -> None:
    print(value)
    lines.append(str(value))


def mask(token: str) -> str:
    if not token or ":" not in token:
        return "<invalid>"
    return token.split(":", 1)[0] + ":***"


def http_get(url: str, timeout: float = 4.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return response.status, response.read(300).decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, str(exc.reason)
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"


async def check_db() -> None:
    async with engine.connect() as conn:
        result = await conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"))
        tables = [row[0] for row in result]
    say(f"  Tables ({len(tables)}): {', '.join(tables) or '(none)'}")


def main() -> None:
    say("=== Cyber Arena Doctor ===")
    say(f"Python : {platform.python_version()} ({sys.executable})")
    say(f"CWD    : {Path.cwd()}")

    env = Path(".env")
    if not env.exists():
        say("[FAIL] .env missing - run run_on_cloudflare.bat once")
    else:
        values = {}
        for line in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
        tok = values.get("BOT_TOKEN", "")
        valid = bool(re.fullmatch(r"\d+:[A-Za-z0-9_-]{20,}", tok))
        say(f"[{'OK' if valid else 'FAIL'}] BOT_TOKEN : {mask(tok)}")
        say(f"      WEB_BASE_URL : {values.get('WEB_BASE_URL', '(missing)')}")
        say(f"      OWNER_TG_ID  : {values.get('OWNER_TG_ID') or '(not set; /debug disabled)'}")
        say(f"      DATABASE_URL : {values.get('DATABASE_URL', '(default)')}")
        if valid:
            code, body = http_get(f"https://api.telegram.org/bot{tok}/getMe", timeout=8)
            if code == 200:
                try:
                    me = json.loads(body).get("result", {})
                    say(f"[OK] Telegram getMe : @{me.get('username')} (id={me.get('id')})")
                except Exception:
                    say(f"[WARN] getMe 200 but unexpected body: {str(body)[:120]}")
            else:
                say(f"[FAIL] Telegram getMe : {code} {str(body)[:160]}")

    say("--- Imports ---")
    for mod in (
        "aiogram", "fastapi", "uvicorn", "sqlalchemy", "aiosqlite",
        "apscheduler", "jinja2", "itsdangerous", "pydantic_settings",
    ):
        try:
            __import__(mod)
            say(f"  OK   {mod}")
        except Exception as exc:
            say(f"  FAIL {mod}: {exc}")
    try:
        import app.main  # noqa: F401
        import app.bot   # noqa: F401
        import app.web   # noqa: F401
        say("  OK   app.main / app.bot / app.web")
    except Exception as exc:
        say(f"  FAIL app import: {type(exc).__name__}: {exc}")

    say("--- Database ---")
    try:
        asyncio.run(check_db())
    except Exception as exc:
        say(f"  DB ERROR: {type(exc).__name__}: {exc}")

    say("--- Panel / Tunnel ---")
    with socket.socket() as sock:
        sock.settimeout(1)
        try:
            sock.connect(("127.0.0.1", settings.port))
            say(f"  OK   local port {settings.port} is listening")
        except Exception:
            say(f"  [--] local port {settings.port} is NOT listening (bot not running?)")
    code, body = http_get(f"http://127.0.0.1:{settings.port}/health", timeout=2)
    say(f"  Local /health : {code} {str(body)[:120]}")
    base = get_web_base_url()
    if "trycloudflare.com" in base:
        code, body = http_get(f"{base.rstrip('/')}/health", timeout=6)
        say(f"  Tunnel /health : {code} {str(body)[:120]}")
    say(f"  cloudflared.exe : {'OK' if Path('cloudflared.exe').exists() else 'MISSING'}")
    log = Path("cloudflared.log")
    if log.exists():
        urls = re.findall(r"https://[a-z0-9-]+\.trycloudflare\.com", log.read_text(encoding="utf-8", errors="ignore"))
        say(f"  cloudflared.log URL : {urls[-1] if urls else '(none yet)'}")
    pid_file = Path("cloudflared.pid")
    if pid_file.exists():
        say(f"  cloudflared.pid : {pid_file.read_text().strip()}")

    report = Path("doctor_report.txt")
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    say("")
    say(f"Saved report: {report.resolve()} (token masked)")


if __name__ == "__main__":
    main()
