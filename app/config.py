from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = "CHANGE_ME"
    database_url: str = "sqlite+aiosqlite:///./cyber_arena.db"
    web_secret: str = "change-this-secret"
    web_base_url: str = "http://127.0.0.1:8000"
    tz: str = "Asia/Tehran"
    default_group_chat_id: int | None = None
    owner_tg_id: int | None = None
    host: str = "127.0.0.1"
    port: int = 8000

    @field_validator("owner_tg_id", "default_group_chat_id", mode="before")
    @classmethod
    def _empty_to_none(cls, value):
        return None if value == "" else value


settings = Settings()


def get_web_base_url() -> str:
    """Read WEB_BASE_URL fresh from .env so /panel picks up a restarted Quick Tunnel."""
    try:
        for line in Path(".env").read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("WEB_BASE_URL="):
                value = line.split("=", 1)[1].strip()
                if value.startswith(("http://", "https://")):
                    return value
    except OSError:
        pass
    return settings.web_base_url
