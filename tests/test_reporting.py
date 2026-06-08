import json
import pytest
from pathlib import Path

from seo_agent.reporting.report_generator import ReportGenerator
from seo_agent.models import (
    AuditResult,
    IssueCategory,
    PageData,
    SEOAction,
    SEOIssue,
    Severity,
)


@pytest.fixture
def report_dir(tmp_path):
    return tmp_path / "reports"


@pytest.fixture
def generator(report_dir, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "")
    from seo_agent.config import get_settings
    get_settings.cache_clear()
    return ReportGenerator(output_dir=report_dir)


def _make_result() -> AuditResult:
    return AuditResult(
        site_url="https://example.com",
        pages_crawled=2,
        pages=[
            PageData(
                url="https://example.com/",
                status_code=200,
                title="Example Site",
                meta_description="A sample site for testing",
                h1=["Welcome"],
                word_count=500,
                load_time_ms=450.0,
            ),
            PageData(
                url="https://example.com/about",
                status_code=200,
                title="About Us",
                meta_description="About the company",
                h1=["About"],
                word_count=300,
                load_time_ms=600.0,
            ),
        ],
        issues=[
            SEOIssue(
                id="missing_sitemap",
                category=IssueCategory.TECHNICAL,
                severity=Severity.HIGH,
                page_url="https://example.com",
                message="XML Sitemap missing",
                recommendation="Create sitemap.xml",
                why="Helps Google index pages",
            ),
        ],
        actions=[
            SEOAction(
                id="action_1",
                priority=1,
                title="Create sitemap",
                description="Add sitemap.xml",
                page_url="https://example.com",
                effort="low",
                impact="high",
                category=IssueCategory.TECHNICAL,
            ),
        ],
        score=72.5,
    )


class TestReportGenerator:
    def test_save_creates_md_file(self, generator, report_dir):
        result = _make_result()
        path = generator.save(result, "Test strategy text")
        assert path.exists()
        assert path.suffix == ".md"
        assert "example.com" in path.name

    def test_save_creates_json_file(self, generator, report_dir):
        result = _make_result()
        path = generator.save(result, "Strategy")
        json_path = path.with_suffix(".json")
        assert json_path.exists()
        data = json.loads(json_path.read_text(encoding="utf-8"))
        assert data["site_url"] == "https://example.com"
        assert data["score"] == 72.5

    def test_markdown_content(self, generator):
        result = _make_result()
        path = generator.save(result, "Our strategy here")
        content = path.read_text(encoding="utf-8")
        assert "# SEO Audit Report" in content
        assert "example.com" in content
        assert "72.5/100" in content
        assert "Our strategy here" in content
        assert "XML Sitemap missing" in content
        assert "Create sitemap" in content

    def test_json_structure(self, generator):
        result = _make_result()
        path = generator.save(result, "Strategy")
        data = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        assert "issues" in data
        assert "actions" in data
        assert len(data["issues"]) == 1
        assert data["issues"][0]["id"] == "missing_sitemap"
        assert data["actions"][0]["priority"] == 1

    def test_output_dir_created(self, tmp_path, monkeypatch):
        monkeypatch.setenv("OPENAI_API_KEY", "")
        from seo_agent.config import get_settings
        get_settings.cache_clear()
        new_dir = tmp_path / "nested" / "reports"
        gen = ReportGenerator(output_dir=new_dir)
        assert new_dir.exists()
