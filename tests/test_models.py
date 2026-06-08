from seo_agent.models import (
    AuditResult,
    IssueCategory,
    PageData,
    SEOAction,
    SEOIssue,
    Severity,
)


class TestSeverityEnum:
    def test_values(self):
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"
        assert Severity.INFO.value == "info"

    def test_string_comparison(self):
        assert Severity.CRITICAL == "critical"
        assert Severity.HIGH == "high"


class TestIssueCategoryEnum:
    def test_values(self):
        assert IssueCategory.TECHNICAL.value == "technical"
        assert IssueCategory.ON_PAGE.value == "on_page"
        assert IssueCategory.CONTENT.value == "content"
        assert IssueCategory.PERFORMANCE.value == "performance"
        assert IssueCategory.OFF_PAGE.value == "off_page"


class TestPageData:
    def test_defaults(self):
        page = PageData(url="https://example.com", status_code=200)
        assert page.title == ""
        assert page.meta_description == ""
        assert page.h1 == []
        assert page.h2 == []
        assert page.headings == {}
        assert page.canonical == ""
        assert page.robots_meta == ""
        assert page.og_tags == {}
        assert page.images == []
        assert page.internal_links == []
        assert page.external_links == []
        assert page.word_count == 0
        assert page.schema_types == []
        assert page.load_time_ms == 0
        assert page.html_size_bytes == 0
        assert page.has_https is False
        assert page.content_text == ""

    def test_full_construction(self):
        page = PageData(
            url="https://example.com/page",
            status_code=200,
            title="Test",
            meta_description="Desc",
            h1=["H1"],
            h2=["H2"],
            word_count=100,
        )
        assert page.url == "https://example.com/page"
        assert page.status_code == 200
        assert page.title == "Test"
        assert page.word_count == 100


class TestSEOIssue:
    def test_construction(self):
        issue = SEOIssue(
            id="test_id",
            category=IssueCategory.TECHNICAL,
            severity=Severity.HIGH,
            page_url="https://example.com",
            message="Test message",
            recommendation="Fix it",
            why="Because",
        )
        assert issue.id == "test_id"
        assert issue.category == IssueCategory.TECHNICAL
        assert issue.severity == Severity.HIGH
        assert issue.why == "Because"

    def test_why_defaults_empty(self):
        issue = SEOIssue(
            id="x",
            category=IssueCategory.ON_PAGE,
            severity=Severity.LOW,
            page_url="url",
            message="msg",
            recommendation="rec",
        )
        assert issue.why == ""


class TestSEOAction:
    def test_construction(self):
        action = SEOAction(
            id="a1",
            priority=1,
            title="Fix title",
            description="Add a title",
            page_url="https://example.com",
            effort="low",
            impact="high",
            category=IssueCategory.ON_PAGE,
        )
        assert action.priority == 1
        assert action.effort == "low"
        assert action.impact == "high"


class TestAuditResult:
    def test_construction(self):
        result = AuditResult(
            site_url="https://example.com",
            pages_crawled=1,
            pages=[],
            issues=[],
            actions=[],
            score=50.0,
        )
        assert result.site_url == "https://example.com"
        assert result.summary == ""
        assert result.report_path == ""
