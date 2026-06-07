from seo_agent.knowledge.seo_knowledge import get_rule_by_id
from seo_agent.models import (
    AuditResult,
    IssueCategory,
    PageData,
    SEOAction,
    SEOIssue,
    Severity,
)


class SEOAnalyzer:
    TITLE_MIN = 30
    TITLE_MAX = 60
    META_MIN = 120
    META_MAX = 160
    THIN_CONTENT_WORDS = 300

    def analyze_site(
        self,
        site_url: str,
        pages: list[PageData],
        robots_info: dict,
        sitemap_info: dict,
    ) -> AuditResult:
        issues: list[SEOIssue] = []

        issues.extend(self._check_site_level(site_url, robots_info, sitemap_info))
        for page in pages:
            issues.extend(self._analyze_page(page))

        issues.extend(self._check_duplicates(pages))

        actions = self._prioritize_actions(issues)
        score = self._calculate_score(pages, issues)

        return AuditResult(
            site_url=site_url,
            pages_crawled=len(pages),
            pages=pages,
            issues=issues,
            actions=actions,
            score=score,
        )

    def _check_site_level(
        self, site_url: str, robots_info: dict, sitemap_info: dict
    ) -> list[SEOIssue]:
        issues = []

        if not site_url.startswith("https"):
            rule = get_rule_by_id("https")
            issues.append(SEOIssue(
                id="missing_https",
                category=IssueCategory.TECHNICAL,
                severity=Severity.CRITICAL,
                page_url=site_url,
                message="سایت HTTPS نیست",
                recommendation=rule["fix"] if rule else "SSL نصب کنید",
                why=rule["why"] if rule else "",
            ))

        if not robots_info.get("exists"):
            rule = get_rule_by_id("robots_txt")
            issues.append(SEOIssue(
                id="missing_robots_txt",
                category=IssueCategory.TECHNICAL,
                severity=Severity.MEDIUM,
                page_url=site_url,
                message="فایل robots.txt پیدا نشد",
                recommendation=rule["fix"] if rule else "robots.txt بسازید",
                why=rule["why"] if rule else "",
            ))

        if not sitemap_info.get("exists"):
            rule = get_rule_by_id("sitemap")
            issues.append(SEOIssue(
                id="missing_sitemap",
                category=IssueCategory.TECHNICAL,
                severity=Severity.HIGH,
                page_url=site_url,
                message="XML Sitemap پیدا نشد",
                recommendation=rule["fix"] if rule else "sitemap.xml بسازید",
                why=rule["why"] if rule else "",
            ))

        return issues

    def _analyze_page(self, page: PageData) -> list[SEOIssue]:
        issues = []

        if page.status_code == 0:
            issues.append(SEOIssue(
                id="page_unreachable",
                category=IssueCategory.TECHNICAL,
                severity=Severity.CRITICAL,
                page_url=page.url,
                message="صفحه قابل دسترسی نیست",
                recommendation="خطای اتصال یا timeout را بررسی کنید",
                why="صفحات unreachable index نمی‌شوند",
            ))
            return issues

        if page.status_code >= 400:
            issues.append(SEOIssue(
                id="broken_page",
                category=IssueCategory.TECHNICAL,
                severity=Severity.CRITICAL,
                page_url=page.url,
                message=f"HTTP {page.status_code}",
                recommendation="صفحه را fix یا 301 redirect کنید",
                why="خطاهای 4xx/5xx indexability را خراب می‌کنند",
            ))

        if "noindex" in page.robots_meta.lower():
            issues.append(SEOIssue(
                id="noindex_on_page",
                category=IssueCategory.TECHNICAL,
                severity=Severity.HIGH,
                page_url=page.url,
                message="صفحه noindex دارد",
                recommendation="اگر صفحه مهم است noindex را بردارید",
                why="noindex = گوگل index نمی‌کند",
            ))

        if not page.title:
            rule = get_rule_by_id("title_tag")
            issues.append(SEOIssue(
                id="missing_title",
                category=IssueCategory.ON_PAGE,
                severity=Severity.CRITICAL,
                page_url=page.url,
                message="Title tag وجود ندارد",
                recommendation=rule["fix"] if rule else "title اضافه کنید",
                why=rule["why"] if rule else "",
            ))
        elif len(page.title) < self.TITLE_MIN:
            issues.append(SEOIssue(
                id="short_title",
                category=IssueCategory.ON_PAGE,
                severity=Severity.HIGH,
                page_url=page.url,
                message=f"Title کوتاه است ({len(page.title)} کاراکتر)",
                recommendation=f"Title را به {self.TITLE_MIN}-{self.TITLE_MAX} کاراکتر برسانید",
                why="Title کوتاه CTR و relevance را کم می‌کند",
            ))
        elif len(page.title) > 70:
            issues.append(SEOIssue(
                id="long_title",
                category=IssueCategory.ON_PAGE,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message=f"Title بلند است ({len(page.title)} کاراکتر)",
                recommendation="Title را کوتاه‌تر کنید تا در SERP truncate نشود",
                why="Title بلند در SERP بریده می‌شود",
            ))

        if not page.meta_description:
            issues.append(SEOIssue(
                id="missing_meta_description",
                category=IssueCategory.ON_PAGE,
                severity=Severity.HIGH,
                page_url=page.url,
                message="Meta description وجود ندارد",
                recommendation="meta description 150-160 کاراکتری بنویسید",
                why="Meta description روی CTR تأثیر مستقیم دارد",
            ))
        elif len(page.meta_description) < 70:
            issues.append(SEOIssue(
                id="short_meta_description",
                category=IssueCategory.ON_PAGE,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message=f"Meta description کوتاه ({len(page.meta_description)} کاراکتر)",
                recommendation=f"به {self.META_MIN}-{self.META_MAX} کاراکتر برسانید",
                why="Description کوتاه فرصت CTR را از دست می‌دهد",
            ))

        if not page.h1:
            issues.append(SEOIssue(
                id="missing_h1",
                category=IssueCategory.ON_PAGE,
                severity=Severity.CRITICAL,
                page_url=page.url,
                message="H1 وجود ندارد",
                recommendation="یک H1 منحصربفرد با keyword اصلی اضافه کنید",
                why="H1 مهم‌ترین heading برای topic relevance",
            ))
        elif len(page.h1) > 1:
            issues.append(SEOIssue(
                id="multiple_h1",
                category=IssueCategory.ON_PAGE,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message=f"{len(page.h1)} H1 پیدا شد",
                recommendation="فقط یک H1 در هر صفحه داشته باشید",
                why="چند H1 ساختار semantic را ضعیف می‌کند",
            ))

        missing_alt = [img for img in page.images if not img.get("alt", "").strip()]
        if missing_alt:
            issues.append(SEOIssue(
                id="missing_alt_text",
                category=IssueCategory.ON_PAGE,
                severity=Severity.HIGH,
                page_url=page.url,
                message=f"{len(missing_alt)} تصویر بدون alt text",
                recommendation="alt text توصیفی برای همه تصاویر بنویسید",
                why="Alt text برای accessibility و image SEO",
            ))

        if page.word_count < self.THIN_CONTENT_WORDS and page.status_code == 200:
            issues.append(SEOIssue(
                id="thin_content",
                category=IssueCategory.CONTENT,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message=f"محتوای کم ({page.word_count} کلمه)",
                recommendation="محتوا را غنی‌تر کنید: FAQ، examples، data",
                why="Thin content معمولاً رتبه نمی‌گیرد",
            ))

        if not page.schema_types and page.status_code == 200:
            issues.append(SEOIssue(
                id="missing_schema",
                category=IssueCategory.TECHNICAL,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message="Structured data (Schema.org) پیدا نشد",
                recommendation="JSON-LD schema مناسب نوع صفحه اضافه کنید",
                why="Schema rich snippets و CTR را بهبود می‌دهد",
            ))

        if not page.canonical and page.status_code == 200:
            issues.append(SEOIssue(
                id="missing_canonical",
                category=IssueCategory.TECHNICAL,
                severity=Severity.MEDIUM,
                page_url=page.url,
                message="Canonical tag وجود ندارد",
                recommendation="canonical tag به URL اصلی صفحه اضافه کنید",
                why="از duplicate content جلوگیری می‌کند",
            ))

        if page.load_time_ms > 3000:
            issues.append(SEOIssue(
                id="slow_page",
                category=IssueCategory.PERFORMANCE,
                severity=Severity.HIGH,
                page_url=page.url,
                message=f"صفحه کند ({page.load_time_ms:.0f}ms)",
                recommendation="تصاویر، CSS/JS را optimize کنید، CDN استفاده کنید",
                why="Core Web Vitals روی رتبه تأثیر دارد",
            ))

        if len(page.internal_links) < 2 and page.status_code == 200:
            issues.append(SEOIssue(
                id="weak_internal_links",
                category=IssueCategory.ON_PAGE,
                severity=Severity.LOW,
                page_url=page.url,
                message="لینک داخلی کم",
                recommendation="به صفحات مرتبط لینک داخلی اضافه کنید",
                why="Internal linking PageRank flow را بهبود می‌دهد",
            ))

        if not page.og_tags.get("og:title") and page.status_code == 200:
            issues.append(SEOIssue(
                id="missing_og_tags",
                category=IssueCategory.ON_PAGE,
                severity=Severity.LOW,
                page_url=page.url,
                message="Open Graph tags ناقص",
                recommendation="og:title, og:description, og:image اضافه کنید",
                why="OG tags sharing در social media را بهبود می‌دهد",
            ))

        return issues

    def _check_duplicates(self, pages: list[PageData]) -> list[SEOIssue]:
        issues = []
        title_map: dict[str, list[str]] = {}
        for page in pages:
            if page.title:
                title_map.setdefault(page.title, []).append(page.url)

        for title, urls in title_map.items():
            if len(urls) > 1:
                issues.append(SEOIssue(
                    id="duplicate_title",
                    category=IssueCategory.ON_PAGE,
                    severity=Severity.MEDIUM,
                    page_url=urls[0],
                    message=f"Title تکراری در {len(urls)} صفحه: '{title[:50]}'",
                    recommendation="هر صفحه title منحصربفرد داشته باشد",
                    why="Duplicate titles confusion برای گوگل ایجاد می‌کند",
                ))

        return issues

    def _prioritize_actions(self, issues: list[SEOIssue]) -> list[SEOAction]:
        severity_order = {
            Severity.CRITICAL: 0,
            Severity.HIGH: 1,
            Severity.MEDIUM: 2,
            Severity.LOW: 3,
            Severity.INFO: 4,
        }
        sorted_issues = sorted(issues, key=lambda i: severity_order[i.severity])

        actions = []
        seen_ids: set[str] = set()
        for idx, issue in enumerate(sorted_issues):
            action_key = f"{issue.id}:{issue.page_url}"
            if action_key in seen_ids:
                continue
            seen_ids.add(action_key)

            impact = "high" if issue.severity in (Severity.CRITICAL, Severity.HIGH) else "medium"
            effort = "low" if issue.id in (
                "missing_title", "missing_meta_description", "missing_alt_text", "missing_h1"
            ) else "medium"

            actions.append(SEOAction(
                id=f"action_{idx + 1}",
                priority=idx + 1,
                title=issue.message,
                description=issue.recommendation,
                page_url=issue.page_url,
                effort=effort,
                impact=impact,
                category=issue.category,
            ))

        return actions

    def _calculate_score(self, pages: list[PageData], issues: list[SEOIssue]) -> float:
        if not pages:
            return 0.0

        penalty = 0
        weights = {
            Severity.CRITICAL: 15,
            Severity.HIGH: 8,
            Severity.MEDIUM: 4,
            Severity.LOW: 2,
            Severity.INFO: 0,
        }
        for issue in issues:
            penalty += weights[issue.severity]

        max_penalty = len(pages) * 20
        score = max(0, 100 - (penalty / max(max_penalty, 1)) * 100)
        return round(min(score, 100), 1)
