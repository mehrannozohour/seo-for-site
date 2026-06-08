import pytest
from seo_agent.integrations.telegram.formatter import (
    split_message,
    format_audit_summary,
    format_strategy,
)
from seo_agent.models import (
    AuditResult,
    IssueCategory,
    PageData,
    SEOAction,
    SEOIssue,
    Severity,
)


def _make_result(score=75.0, num_issues=3, summary="") -> AuditResult:
    issues = [
        SEOIssue(
            id=f"issue_{i}",
            category=IssueCategory.TECHNICAL,
            severity=Severity.CRITICAL if i == 0 else Severity.MEDIUM,
            page_url="https://example.com/page",
            message=f"Issue number {i}",
            recommendation=f"Fix {i}",
        )
        for i in range(num_issues)
    ]
    actions = [
        SEOAction(
            id=f"action_{i}",
            priority=i + 1,
            title=f"Action {i}",
            description=f"Do action {i}",
            page_url="https://example.com/page",
            effort="low",
            impact="high",
            category=IssueCategory.TECHNICAL,
        )
        for i in range(min(num_issues, 5))
    ]
    return AuditResult(
        site_url="https://example.com",
        pages_crawled=5,
        pages=[PageData(url="https://example.com/", status_code=200)],
        issues=issues,
        actions=actions,
        score=score,
        summary=summary,
    )


class TestSplitMessage:
    def test_short_message_no_split(self):
        text = "Hello world"
        result = split_message(text, limit=100)
        assert result == ["Hello world"]

    def test_long_message_splits(self):
        text = "\n".join([f"Line {i}" for i in range(200)])
        result = split_message(text, limit=100)
        assert len(result) > 1
        for chunk in result:
            assert len(chunk) <= 100

    def test_empty_string(self):
        result = split_message("", limit=100)
        assert result == [""]

    def test_single_long_line_not_split(self):
        # A single line with no newlines cannot be split at line boundaries
        text = "x" * 5000
        result = split_message(text, limit=4000)
        assert len(result) == 1
        assert result[0] == text

    def test_respects_line_boundaries(self):
        text = "line1\nline2\nline3"
        result = split_message(text, limit=12)
        # Should split between lines
        assert all("\n" not in chunk.strip() or len(chunk) <= 12 for chunk in result)


class TestFormatAuditSummary:
    def test_contains_site_url(self):
        result = _make_result()
        text = format_audit_summary(result)
        assert "example.com" in text

    def test_contains_score(self):
        result = _make_result(score=82.5)
        text = format_audit_summary(result)
        assert "82.5" in text

    def test_high_score_green_emoji(self):
        result = _make_result(score=85.0)
        text = format_audit_summary(result)
        assert "🟢" in text

    def test_medium_score_yellow_emoji(self):
        result = _make_result(score=55.0)
        text = format_audit_summary(result)
        assert "🟡" in text

    def test_low_score_red_emoji(self):
        result = _make_result(score=20.0)
        text = format_audit_summary(result)
        assert "🔴" in text

    def test_includes_trend_when_provided(self):
        result = _make_result()
        text = format_audit_summary(result, trend="improving +5")
        assert "improving +5" in text

    def test_shows_critical_issues(self):
        result = _make_result(num_issues=3)
        text = format_audit_summary(result)
        assert "Issue number 0" in text  # critical issue

    def test_shows_actions(self):
        result = _make_result(num_issues=3)
        text = format_audit_summary(result)
        assert "Action 0" in text


class TestFormatStrategy:
    def test_empty_summary(self):
        result = _make_result(summary="")
        assert format_strategy(result) == ""

    def test_with_summary(self):
        result = _make_result(summary="Focus on technical fixes first")
        text = format_strategy(result)
        assert "Focus on technical fixes first" in text
        assert "استراتژی" in text
