from pathlib import Path
from typing import Literal
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]


def normalize_database_url(url: str) -> str:
    """Adapt a provider URL (postgres://...?sslmode=require) for SQLAlchemy + asyncpg."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+asyncpg://" + url[len(prefix):]
            break

    parts = urlsplit(url)
    params = []
    for key, value in parse_qsl(parts.query):
        if key == "sslmode":
            params.append(("ssl", value))
        elif key == "channel_binding":
            continue  # not supported by asyncpg
        else:
            params.append((key, value))
    return urlunsplit(parts._replace(query=urlencode(params)))


class Settings(BaseSettings):
    database_url: str
    db_pool_size: int = 5
    redis_url: str | None = None
    jwt_secret: str
    jwt_algorithm : str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    hold_minutes: int = 5
    payment_webhook_secret: str
    mock_gateway_enabled: bool = False
    run_workers: bool = True
    cleanup_interval_seconds: int = 30
    outbox_interval_seconds: int = 5
    outbox_max_attempts: int = 5

    # comma-separated list of allowed browser origins
    cors_origins: str = "http://localhost:5173"

    # console: log only; smtp: local Mailpit; brevo: production HTTP API
    email_backend: Literal["console", "smtp", "brevo"] = "console"
    email_from: str = "Seat Lock <tickets@seatlock.local>"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    brevo_api_key: str | None = None
    frontend_url: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=ROOT_DIR/".env", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def _fix_database_url(cls, v: str) -> str:
        return normalize_database_url(v)

    @field_validator("redis_url")
    @classmethod
    def _empty_is_none(cls, v: str | None) -> str | None:
        return v or None

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.cors_origins.split(",") if o.strip()]

settings= Settings()
