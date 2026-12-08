from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal
from pydantic import field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=("../.env", ".env"), extra="ignore")
    app_env: str = "development"
    database_url: str = "postgresql+psycopg://feedback:change-me@localhost:5432/feedback"
    frontend_url: str = "http://localhost:5173"
    allowed_origins: str = "http://localhost:5173"
    cookie_secure: bool = False
    session_hours: int = 12
    openai_api_key: str = ""
    openai_model: str = "gpt-4.1-mini"
    ai_enabled: bool = False
    ai_provider: Literal["openai", "ollama"] = "openai"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:1.7b"
    demo_password: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "feedback@example.edu"
    smtp_tls: bool = True

    @field_validator("database_url", mode="before")
    @classmethod
    def postgres_driver(cls, value):
        for prefix in ("postgres://", "postgresql://"):
            if isinstance(value, str) and value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @property
    def ai_configured(self):
        return self.ai_enabled and (bool(self.ollama_model) if self.ai_provider == "ollama" else bool(self.openai_api_key))

    @property
    def ai_model(self):
        return self.ollama_model if self.ai_provider == "ollama" else self.openai_model

    @property
    def origins(self):
        return [x.strip().rstrip("/") for x in self.allowed_origins.split(",") if x.strip()]


@lru_cache
def get_settings():
    settings = Settings()
    if not settings.database_url.startswith("postgresql"):
        raise ValueError("PostgreSQL is required; browser storage and SQLite are unsupported")
    if settings.app_env == "production":
        if not settings.cookie_secure or any(not x.startswith("https://") for x in settings.origins):
            raise ValueError("Production requires secure cookies and HTTPS origins")
    return settings
