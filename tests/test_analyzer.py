import pytest
from seo_agent.analyzer.seo_analyzer import SEOAnalyzer
from seo_agent.models import (
    IssueCategory,
    PageData,
    Severity,
)


@pytest.fixture
def analyzer():
    return SEOAnalyzer()


def _make_page(**kwargs) -> PageData:
    defaults = {
        "url": "https://example.com/page",
        "status_code": 200,
        "title": "A Good Title for SEO Testing Purpose",
        "meta_description": "A meta description that is long enough to pass the minimum threshold for SEO analysis tools.",
        "h1": ["Main Heading"],
        "h2": ["Sub Heading"],
        "headings": {"h1": ["Main Heading"], "h2": ["Sub Heading"]},
        "canonical": "https://example.com/page",
        "robots_meta": "",
        "og_tags": {"og:title": "OG Title"},
        "images": [{"src": "img.png", "alt": "description"}],
        "internal_links": ["https://example.com/a", "https://example.com/b", "https://example.com/c"],
        "external_links": [],
        "word_count": 500,
        "schema_types": ["Article"],
        "load_time_ms": 800,
        "html_size_bytes": 5000,
        "has_https": True,
        "content_text": "Sample content text",
    }
    defaults.update(kwargs)
    return PageData(**defaults)


class TestCheckSiteLevel:
    def test_missing_https(self, analyzer):
        issues = analyzer._check_site_level(
            "http://example.com", {"exists": True}, {"exists": True}
        )
        assert any(i.id == "missing_https" for i in issues)
        assert issues[0].severity == Severity.CRITICAL

    def test_https_no_issue(self, analyzer):
        issues = analyzer._check_site_level(
            "https://example.com", {"exists": True}, {"exists": True}
        )
        assert not any(i.id == "missing_https" for i in issues)

    def test_missing_robots_txt(self, analyzer):
        issues = analyzer._check_site_level(
            "https://example.com", {"exists": False}, {"exists": True}
        )
        assert any(i.id == "missing_robots_txt" for i in issues)

    def test_missing_sitemap(self, analyzer):
        issues = analyzer._check_site_level(
            "https://example.com", {"exists": True}, {"exists": False}
        )
        assert any(i.id == "missing_sitemap" for i in issues)

    def test_all_present(self, analyzer):
        issues = analyzer._check_site_level(
            "https://example.com", {"exists": True}, {"exists": True}
        )
        assert len(issues) == 0


class TestAnalyzePage:
    def test_page_unreachable(self, analyzer):
        page = _make_page(status_code=0)
        issues = analyzer._analyze_page(page)
        assert len(issues) == 1
        assert issues[0].id == "page_unreachable"

    def test_broken_page_4xx(self, analyzer):
        page = _make_page(status_code=404)
        issues = analyzer._analyze_page(page)
        assert any(i.id == "broken_page" for i in issues)

    def test_noindex_detected(self, analyzer):
        page = _make_page(robots_meta="noindex, follow")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "noindex_on_page" for i in issues)

    def test_missing_title(self, analyzer):
        page = _make_page(title="")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_title" for i in issues)

    def test_short_title(self, analyzer):
        page = _make_page(title="Short")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "short_title" for i in issues)

    def test_long_title(self, analyzer):
        page = _make_page(title="x" * 75)
        issues = analyzer._analyze_page(page)
        assert any(i.id == "long_title" for i in issues)

    def test_missing_meta_description(self, analyzer):
        page = _make_page(meta_description="")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_meta_description" for i in issues)

    def test_short_meta_description(self, analyzer):
        page = _make_page(meta_description="Too short")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "short_meta_description" for i in issues)

    def test_missing_h1(self, analyzer):
        page = _make_page(h1=[])
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_h1" for i in issues)

    def test_multiple_h1(self, analyzer):
        page = _make_page(h1=["First H1", "Second H1"])
        issues = analyzer._analyze_page(page)
        assert any(i.id == "multiple_h1" for i in issues)

    def test_missing_alt_text(self, analyzer):
        page = _make_page(images=[{"src": "img.png", "alt": ""}])
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_alt_text" for i in issues)

    def test_thin_content(self, analyzer):
        page = _make_page(word_count=50)
        issues = analyzer._analyze_page(page)
        assert any(i.id == "thin_content" for i in issues)

    def test_missing_schema(self, analyzer):
        page = _make_page(schema_types=[])
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_schema" for i in issues)

    def test_missing_canonical(self, analyzer):
        page = _make_page(canonical="")
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_canonical" for i in issues)

    def test_slow_page(self, analyzer):
        page = _make_page(load_time_ms=5000)
        issues = analyzer._analyze_page(page)
        assert any(i.id == "slow_page" for i in issues)

    def test_weak_internal_links(self, analyzer):
        page = _make_page(internal_links=["https://example.com/one"])
        issues = analyzer._analyze_page(page)
        assert any(i.id == "weak_internal_links" for i in issues)

    def test_missing_og_tags(self, analyzer):
        page = _make_page(og_tags={})
        issues = analyzer._analyze_page(page)
        assert any(i.id == "missing_og_tags" for i in issues)

    def test_healthy_page_no_issues(self, analyzer):
        page = _make_page()
        issues = analyzer._analyze_page(page)
        assert len(issues) == 0


class TestCheckDuplicates:
    def test_duplicate_titles(self, analyzer):
        pages = [
            _make_page(url="https://example.com/a", title="Same Title Here Again"),
            _make_page(url="https://example.com/b", title="Same Title Here Again"),
        ]
        issues = analyzer._check_duplicates(pages)
        assert any(i.id == "duplicate_title" for i in issues)

    def test_unique_titles_no_issues(self, analyzer):
        pages = [
            _make_page(url="https://example.com/a", title="Title One That Is Long"),
            _make_page(url="https://example.com/b", title="Title Two That Is Long"),
        ]
        issues = analyzer._check_duplicates(pages)
        assert len(issues) == 0


class TestPrioritizeActions:
    def test_critical_before_low(self, analyzer):
        page = _make_page(
            title="",
            meta_description="",
            h1=[],
            canonical="",
            schema_types=[],
            og_tags={},
            word_count=50,
            images=[{"src": "x.png", "alt": ""}],
            internal_links=[],
        )
        issues = analyzer._analyze_page(page)
        actions = analyzer._prioritize_actions(issues)
        assert len(actions) > 0
        # First action should come from a critical issue
        assert actions[0].impact == "high"

    def test_deduplicates_actions(self, analyzer):
        page1 = _make_page(url="https://example.com/a", title="")
        page2 = _make_page(url="https://example.com/a", title="")
        issues = analyzer._analyze_page(page1) + analyzer._analyze_page(page2)
        actions = analyzer._prioritize_actions(issues)
        action_keys = [f"{a.title}:{a.page_url}" for a in actions]
        assert len(action_keys) == len(set(action_keys))


class TestCalculateScore:
    def test_no_pages_returns_zero(self, analyzer):
        assert analyzer._calculate_score([], []) == 0.0

    def test_no_issues_high_score(self, analyzer):
        pages = [_make_page()]
        assert analyzer._calculate_score(pages, []) == 100.0

    def test_critical_issues_reduce_score(self, analyzer):
        pages = [_make_page()]
        page = _make_page(title="", h1=[], status_code=200)
        issues = analyzer._analyze_page(page)
        score = analyzer._calculate_score(pages, issues)
        assert score < 100.0

    def test_score_bounded_0_to_100(self, analyzer):
        pages = [_make_page()]
        from seo_agent.models import SEOIssue
        many_issues = [
            SEOIssue(
                id=f"issue_{i}",
                category=IssueCategory.TECHNICAL,
                severity=Severity.CRITICAL,
                page_url="https://example.com",
                message="test",
                recommendation="fix",
            )
            for i in range(100)
        ]
        score = analyzer._calculate_score(pages, many_issues)
        assert 0.0 <= score <= 100.0


class TestAnalyzeSite:
    def test_full_audit(self, analyzer):
        pages = [_make_page()]
        result = analyzer.analyze_site(
            "https://example.com", pages, {"exists": True}, {"exists": True}
        )
        assert result.site_url == "https://example.com"
        assert result.pages_crawled == 1
        assert result.pages == pages
        assert isinstance(result.score, float)
        assert isinstance(result.issues, list)
        assert isinstance(result.actions, list)
