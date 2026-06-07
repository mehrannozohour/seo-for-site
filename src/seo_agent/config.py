from pathlib import Path
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    pagespeed_api_key: str = ""

    crawl_delay_seconds: float = 1.5
    max_pages: int = 50
    request_timeout: int = 30

    data_dir: Path = Path("data")
    config_path: Path = Path("config/settings.yaml")

    telegram_bot_token: str = ""
    telegram_allowed_user_ids: str = ""

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key and self.openai_api_key.startswith("sk-"))

    @property
    def has_telegram(self) -> bool:
        return bool(self.telegram_bot_token)

    @property
    def allowed_telegram_user_ids(self) -> set[int]:
        if not self.telegram_allowed_user_ids.strip():
            return set()
        ids = set()
        for part in self.telegram_allowed_user_ids.split(","):
            part = part.strip()
            if part.isdigit():
                ids.add(int(part))
        return ids


@lru_cache
def get_settings() -> Settings:
    return Settings()
