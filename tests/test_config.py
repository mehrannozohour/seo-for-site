import pytest
from seo_agent.config import Settings


class TestSettings:
    def test_has_openai_true(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "sk-testkey123")
        s = Settings()
        assert s.has_openai is True

    def test_has_openai_false_empty(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        s = Settings()
        assert s.has_openai is False

    def test_has_openai_false_invalid_prefix(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "not-a-valid-key")
        s = Settings()
        assert s.has_openai is False

    def test_has_telegram_true(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:ABC")
        s = Settings()
        assert s.has_telegram is True

    def test_has_telegram_false(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "")
        s = Settings()
        assert s.has_telegram is False

    def test_allowed_telegram_user_ids_empty(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "")
        s = Settings()
        assert s.allowed_telegram_user_ids == set()

    def test_allowed_telegram_user_ids_single(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "12345")
        s = Settings()
        assert s.allowed_telegram_user_ids == {12345}

    def test_allowed_telegram_user_ids_multiple(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "111, 222 ,333")
        s = Settings()
        assert s.allowed_telegram_user_ids == {111, 222, 333}

    def test_allowed_telegram_user_ids_ignores_non_digits(self, monkeypatch):
        monkeypatch.setenv("TELEGRAM_ALLOWED_USER_IDS", "111,abc,222")
        s = Settings()
        assert s.allowed_telegram_user_ids == {111, 222}

    def test_defaults(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        s = Settings()
        assert s.crawl_delay_seconds == 1.5
        assert s.max_pages == 50
        assert s.request_timeout == 30
        assert s.openai_model == "gpt-4o-mini"
