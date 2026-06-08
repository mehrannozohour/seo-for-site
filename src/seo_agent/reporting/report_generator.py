import json
import logging
from datetime import datetime, timezone
from pathlib import Path

from seo_agent.config import get_settings
from seo_agent.models import AuditResult

logger = logging.getLogger(__name__)


class ReportGenerator:
    def __init__(self, output_dir: Path | None = None):
        settings = get_settings()
        self.output_dir = output_dir or settings.data_dir / "reports"
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save(self, result: AuditResult, strategy: str) -> Path:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        domain = result.site_url.replace("https://", "").replace("http://", "").replace("/", "_")
        filename = f"seo_report_{domain}_{timestamp}.md"
        path = self.output_dir / filename

        content = self._build_markdown(result, strategy)
        try:
            path.write_text(content, encoding="utf-8")
        except OSError as exc:
            logger.error("Failed to write markdown report to %s: %s", path, exc)
            raise

        json_path = path.with_suffix(".json")
        try:
            json_path.write_text(
                json.dumps(self._to_dict(result), ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError as exc:
            logger.error("Failed to write JSON report to %s: %s", json_path, exc)
            raise
        return path

    def _build_markdown(self, result: AuditResult, strategy: str) -> str:
        lines = [
            f"# SEO Audit Report",
            f"",
            f"**Site:** {result.site_url}",
            f"**Date:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            f"**Score:** {result.score}/100",
            f"**Pages Crawled:** {result.pages_crawled}",
            f"**Total Issues:** {len(result.issues)}",
            f"",
            f"---",
            f"",
            f"## Strategy",
            f"",
            strategy,
            f"",
            f"---",
            f"",
            f"## All Issues",
            f"",
        ]

        for issue in result.issues:
            lines.extend([
                f"### [{issue.severity.value.upper()}] {issue.message}",
                f"- **Page:** {issue.page_url}",
                f"- **Category:** {issue.category.value}",
                f"- **Fix:** {issue.recommendation}",
                f"- **Why:** {issue.why}",
                f"",
            ])

        lines.extend(["---", "", "## Prioritized Actions", ""])
        for action in result.actions:
            lines.extend([
                f"### {action.priority}. {action.title}",
                f"- **Page:** {action.page_url}",
                f"- **Action:** {action.description}",
                f"- **Effort:** {action.effort} | **Impact:** {action.impact}",
                f"",
            ])

        lines.extend(["---", "", "## Page Summary", ""])
        for page in result.pages[:20]:
            lines.extend([
                f"### {page.url}",
                f"- Status: {page.status_code}",
                f"- Title: {page.title[:80] if page.title else '(missing)'}",
                f"- Meta: {page.meta_description[:80] if page.meta_description else '(missing)'}",
                f"- H1: {', '.join(page.h1[:2]) if page.h1 else '(missing)'}",
                f"- Words: {page.word_count}",
                f"- Load: {page.load_time_ms:.0f}ms",
                f"",
            ])

        return "\n".join(lines)

    def _to_dict(self, result: AuditResult) -> dict:
        return {
            "site_url": result.site_url,
            "score": result.score,
            "pages_crawled": result.pages_crawled,
            "issues": [
                {
                    "id": i.id,
                    "severity": i.severity.value,
                    "category": i.category.value,
                    "page_url": i.page_url,
                    "message": i.message,
                    "recommendation": i.recommendation,
                }
                for i in result.issues
            ],
            "actions": [
                {
                    "priority": a.priority,
                    "title": a.title,
                    "description": a.description,
                    "page_url": a.page_url,
                    "effort": a.effort,
                    "impact": a.impact,
                }
                for a in result.actions
            ],
        }
