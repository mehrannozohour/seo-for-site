import pytest
from pathlib import Path

from seo_agent.agent.memory import AgentMemory, HumanBehavior
from seo_agent.models import (
    AuditResult,
    IssueCategory,
    PageData,
    SEOAction,
    SEOIssue,
    Severity,
)


@pytest.fixture
def memory(tmp_path):
    return AgentMemory(db_path=tmp_path / "test_memory.db")


def _make_result(site_url="https://example.com", score=75.0) -> AuditResult:
    return AuditResult(
        site_url=site_url,
        pages_crawled=2,
        pages=[PageData(url=f"{site_url}/page1", status_code=200)],
        issues=[
            SEOIssue(
                id="test_issue",
                category=IssueCategory.TECHNICAL,
                severity=Severity.HIGH,
                page_url=f"{site_url}/page1",
                message="Test issue",
                recommendation="Fix it",
            )
        ],
        actions=[
            SEOAction(
                id="action_1",
                priority=1,
                title="Fix test issue",
                description="Do something",
                page_url=f"{site_url}/page1",
                effort="low",
                impact="high",
                category=IssueCategory.TECHNICAL,
            )
        ],
        score=score,
    )


class TestAgentMemory:
    def test_save_and_get_history(self, memory):
        result = _make_result()
        audit_id = memory.save_audit(result)
        assert audit_id > 0

        history = memory.get_history("https://example.com")
        assert len(history) == 1
        assert history[0]["score"] == 75.0
        assert history[0]["pages_crawled"] == 2
        assert history[0]["issues_count"] == 1

    def test_history_returns_most_recent_first(self, memory):
        memory.save_audit(_make_result(score=60.0))
        memory.save_audit(_make_result(score=80.0))
        history = memory.get_history("https://example.com")
        assert history[0]["score"] == 80.0
        assert history[1]["score"] == 60.0

    def test_history_limit(self, memory):
        for i in range(10):
            memory.save_audit(_make_result(score=float(i * 10)))
        history = memory.get_history("https://example.com", limit=3)
        assert len(history) == 3

    def test_history_different_sites(self, memory):
        memory.save_audit(_make_result(site_url="https://a.com"))
        memory.save_audit(_make_result(site_url="https://b.com"))
        assert len(memory.get_history("https://a.com")) == 1
        assert len(memory.get_history("https://b.com")) == 1
        assert len(memory.get_history("https://c.com")) == 0

    def test_get_score_trend_first_audit(self, memory):
        memory.save_audit(_make_result(score=70.0))
        trend = memory.get_score_trend("https://example.com")
        assert "اولین" in trend

    def test_get_score_trend_improvement(self, memory):
        memory.save_audit(_make_result(score=50.0))
        memory.save_audit(_make_result(score=70.0))
        trend = memory.get_score_trend("https://example.com")
        assert "بهبود" in trend

    def test_get_score_trend_decline(self, memory):
        memory.save_audit(_make_result(score=80.0))
        memory.save_audit(_make_result(score=60.0))
        trend = memory.get_score_trend("https://example.com")
        assert "افت" in trend

    def test_get_score_trend_no_change(self, memory):
        memory.save_audit(_make_result(score=70.0))
        memory.save_audit(_make_result(score=70.0))
        trend = memory.get_score_trend("https://example.com")
        assert "بدون تغییر" in trend


class TestHumanBehavior:
    def test_thinking_message_returns_string(self):
        hb = HumanBehavior()
        msg = hb.thinking_message()
        assert isinstance(msg, str)
        assert len(msg) > 0

    def test_action_intro_returns_string(self):
        hb = HumanBehavior()
        intro = hb.action_intro()
        assert isinstance(intro, str)
        assert len(intro) > 0

    def test_format_action(self):
        hb = HumanBehavior()
        action = SEOAction(
            id="a1",
            priority=1,
            title="Fix title",
            description="Add a proper title",
            page_url="https://example.com",
            effort="low",
            impact="high",
            category=IssueCategory.ON_PAGE,
        )
        formatted = hb.format_action(action)
        assert "Fix title" in formatted
        assert "https://example.com" in formatted

    def test_session_plan(self):
        hb = HumanBehavior()
        plan = hb.session_plan("https://example.com", max_actions=5)
        assert "example.com" in plan
        assert "5" in plan
