from itsdangerous import BadSignature, URLSafeTimedSerializer

from app.config import settings


def _ser() -> URLSafeTimedSerializer:
    return URLSafeTimedSerializer(settings.web_secret, salt="cyber-arena-panel")


def make_panel_token(tg_id: int) -> str:
    return _ser().dumps({"uid": tg_id})


def read_panel_token(token: str, max_age: int = 60 * 60 * 24 * 7) -> int | None:
    try:
        data = _ser().loads(token, max_age=max_age)
    except BadSignature:
        return None
    except Exception:
        return None
    uid = data.get("uid")
    return int(uid) if isinstance(uid, int) or (isinstance(uid, str) and uid.isdigit()) else None
