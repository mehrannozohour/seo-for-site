import os
import pytest
from pathlib import Path


@pytest.fixture(autouse=True)
def _env_defaults(monkeypatch, tmp_path):
    """Ensure tests don't read a real .env and use a temp data dir."""
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
    monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_ALLOWED_USER_IDS", raising=False)
    # Clear the lru_cache so each test gets fresh Settings
    from seo_agent.config import get_settings
    get_settings.cache_clear()
