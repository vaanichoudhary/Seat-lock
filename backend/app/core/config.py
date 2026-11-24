from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    jwt_secret: str
    jwt_algorithm : str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    hold_minutes: int = 5
    payment_webhook_secret: str
    mock_gateway_enabled: bool = False   # dev only: lets the website fake the payment gateway
    run_workers: bool = True             # set RUN_WORKERS=false to start the API without background jobs
    cleanup_interval_seconds: int = 30
    outbox_interval_seconds: int = 5
    outbox_max_attempts: int = 5

    # ---- email ----
    # "console": don't send, only log (default; tests use this)
    # "smtp":    send through an SMTP server (on your laptop: Mailpit, inbox at http://localhost:8025)
    email_backend: Literal["console", "smtp"] = "console"
    email_from: str = "Seat Lock <tickets@seatlock.local>"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    frontend_url: str = "http://localhost:5173"   # for links inside emails
    model_config = SettingsConfigDict(env_file=ROOT_DIR/".env", extra="ignore")

settings= Settings()