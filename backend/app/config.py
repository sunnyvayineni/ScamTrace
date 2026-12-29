"""Settings. Every value can be changed with an environment variable or a .env file."""
import secrets
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    database_url: str = f"sqlite:///{(ROOT / 'data' / 'scamtrace.db').as_posix()}"
    redis_url: str = ""                 # empty = run the queue inside this process (one computer)
    secret_key: str = ""                # required when hosted; created for you when running locally
    environment: str = "local"          # local | production
    telegram_bot_token: str = ""
    public_url: str = "http://localhost:8000"
    allowed_origins: str = ""           # only needed if the website is hosted on another address
    trust_proxy: bool = False           # set true behind Render, Nginx and similar, to see real visitor addresses

    min_reporters: int = 3              # different people needed before a campaign is shown publicly
    checks_per_minute: int = 30
    reports_per_hour: int = 20
    api_calls_per_minute: int = 120
    logins_per_minute: int = 8
    token_hours: int = 72
    frontend_dir: str = str(ROOT.parent / "frontend" / "dist")

    @property
    def sqlalchemy_url(self) -> str:
        url = self.database_url
        for old in ("postgres://", "postgresql://"):
            if url.startswith(old):
                return "postgresql+psycopg://" + url[len(old):]
        return url


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not settings.secret_key:
        if settings.environment == "production":
            raise RuntimeError("Set SECRET_KEY to a long random value before running in production.")
        key_file = ROOT / "data" / "secret.key"
        if not key_file.exists():
            key_file.write_text(secrets.token_hex(32))
        settings.secret_key = key_file.read_text().strip()
    return settings
