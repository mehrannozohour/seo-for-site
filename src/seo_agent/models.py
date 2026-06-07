from dataclasses import dataclass, field
from enum import Enum


class Severity(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class IssueCategory(str, Enum):
    TECHNICAL = "technical"
    ON_PAGE = "on_page"
    CONTENT = "content"
    PERFORMANCE = "performance"
    OFF_PAGE = "off_page"


@dataclass
class PageData:
    url: str
    status_code: int
    title: str = ""
    meta_description: str = ""
    h1: list[str] = field(default_factory=list)
    h2: list[str] = field(default_factory=list)
    headings: dict[str, list[str]] = field(default_factory=dict)
    canonical: str = ""
    robots_meta: str = ""
    og_tags: dict[str, str] = field(default_factory=dict)
    images: list[dict] = field(default_factory=list)
    internal_links: list[str] = field(default_factory=list)
    external_links: list[str] = field(default_factory=list)
    word_count: int = 0
    schema_types: list[str] = field(default_factory=list)
    load_time_ms: float = 0
    html_size_bytes: int = 0
    has_https: bool = False
    content_text: str = ""


@dataclass
class SEOIssue:
    id: str
    category: IssueCategory
    severity: Severity
    page_url: str
    message: str
    recommendation: str
    why: str = ""


@dataclass
class SEOAction:
    id: str
    priority: int
    title: str
    description: str
    page_url: str
    effort: str  # low, medium, high
    impact: str  # low, medium, high
    category: IssueCategory


@dataclass
class AuditResult:
    site_url: str
    pages_crawled: int
    pages: list[PageData]
    issues: list[SEOIssue]
    actions: list[SEOAction]
    score: float
    summary: str = ""
    report_path: str = ""
