"""Configuration from the environment (.env locally, Vercel env in production)."""
import os
import secrets

from sqlalchemy.pool import NullPool

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _database_url():
    url = (os.getenv("DATABASE_URL") or "").strip()
    if not url and os.getenv("VERCEL"):
        return "sqlite:////tmp/shifaq.db"          # read-only bundle on Vercel; set DATABASE_URL for real data
    if not url:
        os.makedirs(os.path.join(BASE, "instance"), exist_ok=True)
        return "sqlite:///" + os.path.join(BASE, "instance", "shifaq.db").replace("\\", "/")
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


_PROD = os.getenv("PRODUCTION", "") in ("1", "true") or bool(os.getenv("VERCEL"))


class Config:
    # Production refuses to start without SECRET_KEY (see create_app); dev keeps logins across reloads.
    SECRET_KEY = os.getenv("SECRET_KEY") or (secrets.token_hex(32) if _PROD else "shifaq-dev-only-not-secret")
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    if SQLALCHEMY_DATABASE_URI.startswith("postgresql"):
        SQLALCHEMY_ENGINE_OPTIONS = {"poolclass": NullPool, "connect_args": {"prepare_threshold": None}}
    IS_PRODUCTION = _PROD
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = IS_PRODUCTION
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = IS_PRODUCTION
    WTF_CSRF_TIME_LIMIT = None
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    OPENHOME_API_KEY = os.getenv("OPENHOME_API_KEY", "")
    OPENHOME_AGENT_ID = os.getenv("OPENHOME_AGENT_ID", "")
    VOICE_TRIGGER_PHRASE = os.getenv("VOICE_TRIGGER_PHRASE", "شفا ٹوکن")
