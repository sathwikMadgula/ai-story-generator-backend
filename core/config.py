from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator


class Settings(BaseSettings):
    OPENAI_API_KEY: str
    SERVICE_URL: str = "https://api.openai.com/v1"
    ALLOWED_ORIGINS: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="allow",
        case_sensitive=True
    )

    @field_validator("ALLOWED_ORIGINS")
    def parse_allowed_origins(cls, v):
        if not v:
            return []
        return v.split(",")


settings = Settings()
