import os

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENVIRONMENT = os.getenv("ENVIRONMENT", "sandbox")

ENV_FILES = {
    "sandbox": ".env.sandbox",
    "production": ".env.production",
}

env_file = ENV_FILES.get(ENVIRONMENT)

if env_file is None:
    raise ValueError(f"Unsupported ENVIRONMENT: {ENVIRONMENT}")


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    service_api_key: str
    telemetry_service_url: str = "http://127.0.0.1:8001"
    redis_url: str = "redis://localhost:6379/0"
    debug: bool = False
    fail_rate: float = Field(default=0.0, ge=0.0, le=1.0)

    model_config = SettingsConfigDict(
        env_file=env_file,
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
