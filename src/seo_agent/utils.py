"""Shared utilities used across the SEO agent."""

from __future__ import annotations

import re
from urllib.parse import urlparse

from seo_agent.models import SEOIssue, Severity


def normalize_url(url: str) -> str:
    """Normalize a URL: add scheme if missing, strip trailing slash."""
    url = url.strip()
    if not url:
        return url
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"
    parsed = urlparse(url)
    path = parsed.path.rstrip("/") or "/"
    normalized = f"{parsed.scheme}://{parsed.netloc}{path}"
    if parsed.query:
        normalized += f"?{parsed.query}"
    return normalized


def looks_like_url(text: str) -> bool:
    """Return True if *text* looks like a bare or full URL."""
    text = text.strip()
    if text.startswith(("http://", "https://")):
        return True
    return bool(re.match(r"^[\w.-]+\.[a-z]{2,}", text, re.I))


SEVERITY_ORDER: dict[Severity, int] = {
    Severity.CRITICAL: 0,
    Severity.HIGH: 1,
    Severity.MEDIUM: 2,
    Severity.LOW: 3,
    Severity.INFO: 4,
}

SEVERITY_COLORS: dict[str, str] = {
    "critical": "red",
    "high": "yellow",
    "medium": "blue",
    "low": "dim",
}

SEVERITY_LABELS: dict[str, str] = {
    "critical": "\U0001f534 \u0628\u062d\u0631\u0627\u0646\u06cc",
    "high": "\U0001f7e0 \u0645\u0647\u0645",
    "medium": "\U0001f535 \u0645\u062a\u0648\u0633\u0637",
    "low": "\u26aa \u06a9\u0645",
}


def count_issues_by_severity(issues: list[SEOIssue]) -> dict[str, int]:
    """Count issues grouped by severity value."""
    counts: dict[str, int] = {}
    for issue in issues:
        counts[issue.severity.value] = counts.get(issue.severity.value, 0) + 1
    return counts
