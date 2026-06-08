import pytest
from unittest.mock import patch, MagicMock
from bs4 import BeautifulSoup

from seo_agent.crawler.site_crawler import SiteCrawler


@pytest.fixture
def crawler(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    from seo_agent.config import get_settings
    get_settings.cache_clear()
    return SiteCrawler("https://example.com", max_pages=10)


class TestNormalizeUrl:
    def test_strips_trailing_slash(self, crawler):
        assert crawler._normalize_url("https://example.com/page/") == "https://example.com/page"

    def test_root_stays_as_slash(self, crawler):
        assert crawler._normalize_url("https://example.com/") == "https://example.com/"

    def test_preserves_query(self, crawler):
        result = crawler._normalize_url("https://example.com/page?q=1")
        assert "?q=1" in result

    def test_no_trailing_slash_unchanged(self, crawler):
        assert crawler._normalize_url("https://example.com/page") == "https://example.com/page"


class TestIsInternal:
    def test_same_domain(self, crawler):
        assert crawler._is_internal("https://example.com/path") is True

    def test_different_domain(self, crawler):
        assert crawler._is_internal("https://other.com/path") is False

    def test_relative_path(self, crawler):
        assert crawler._is_internal("/relative/path") is True


class TestExtractLinks:
    def test_extracts_internal_links(self, crawler):
        html = """
        <html><body>
            <a href="/about">About</a>
            <a href="https://example.com/contact">Contact</a>
            <a href="https://external.com">External</a>
        </body></html>
        """
        soup = BeautifulSoup(html, "lxml")
        links = crawler._extract_links(soup, "https://example.com/")
        assert any("about" in link for link in links)
        assert any("contact" in link for link in links)
        assert not any("external.com" in link for link in links)

    def test_ignores_mailto_and_tel(self, crawler):
        html = """
        <html><body>
            <a href="mailto:test@example.com">Email</a>
            <a href="tel:123">Phone</a>
            <a href="#section">Anchor</a>
            <a href="javascript:void(0)">JS</a>
        </body></html>
        """
        soup = BeautifulSoup(html, "lxml")
        links = crawler._extract_links(soup, "https://example.com/")
        assert len(links) == 0

    def test_resolves_relative_links(self, crawler):
        html = '<html><body><a href="page2">Link</a></body></html>'
        soup = BeautifulSoup(html, "lxml")
        links = crawler._extract_links(soup, "https://example.com/dir/")
        assert any("example.com" in link for link in links)


class TestParsePage:
    def test_parses_basic_html(self, crawler):
        html = """
        <html>
        <head>
            <title>Test Page Title</title>
            <meta name="description" content="Meta description here">
            <meta name="robots" content="index, follow">
            <link rel="canonical" href="https://example.com/page">
        </head>
        <body>
            <h1>Main Heading</h1>
            <h2>Sub heading</h2>
            <p>Some content words here to count.</p>
            <img src="photo.jpg" alt="A photo">
            <a href="/internal">Link</a>
            <a href="https://other.com">External</a>
        </body>
        </html>
        """
        page = crawler._parse_page("https://example.com/page", html, 200, 150.0)
        assert page.title == "Test Page Title"
        assert page.meta_description == "Meta description here"
        assert page.robots_meta == "index, follow"
        assert page.canonical == "https://example.com/page"
        assert "Main Heading" in page.h1
        assert "Sub heading" in page.h2
        assert page.status_code == 200
        assert page.load_time_ms == 150.0
        assert page.has_https is True
        assert len(page.images) >= 1
        assert page.images[0]["alt"] == "A photo"

    def test_handles_missing_elements(self, crawler):
        html = "<html><head></head><body><p>Hello</p></body></html>"
        page = crawler._parse_page("https://example.com/", html, 200, 100.0)
        assert page.title == ""
        assert page.meta_description == ""
        assert page.h1 == []
        assert page.canonical == ""

    def test_extracts_schema_types(self, crawler):
        html = """
        <html><head></head><body>
        <script type="application/ld+json">
        {"@type": "Article", "name": "Test"}
        </script>
        </body></html>
        """
        page = crawler._parse_page("https://example.com/", html, 200, 100.0)
        assert "Article" in page.schema_types

    def test_extracts_og_tags(self, crawler):
        html = """
        <html><head>
            <meta property="og:title" content="OG Title">
            <meta property="og:description" content="OG Desc">
        </head><body></body></html>
        """
        page = crawler._parse_page("https://example.com/", html, 200, 100.0)
        assert page.og_tags.get("og:title") == "OG Title"
        assert page.og_tags.get("og:description") == "OG Desc"


class TestCanFetch:
    def test_allows_all_when_no_robots(self, crawler):
        crawler._robots = None
        assert crawler._can_fetch("https://example.com/page") is True

    def test_allows_when_respect_robots_disabled(self, crawler):
        crawler.respect_robots = False
        assert crawler._can_fetch("https://example.com/secret") is True


class TestCrawlerInit:
    def test_base_url_normalized(self, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        from seo_agent.config import get_settings
        get_settings.cache_clear()
        c = SiteCrawler("https://example.com/", max_pages=5)
        assert c.base_url == "https://example.com"
        assert c.domain == "example.com"
        assert c.scheme == "https"
        assert c.max_pages == 5
