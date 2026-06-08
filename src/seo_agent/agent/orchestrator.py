import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from seo_agent.agent.ai_advisor import AIAdvisor
from seo_agent.agent.memory import AgentMemory, HumanBehavior
from seo_agent.analyzer.seo_analyzer import SEOAnalyzer
from seo_agent.crawler.site_crawler import SiteCrawler
from seo_agent.models import AuditResult
from seo_agent.reporting.report_generator import ReportGenerator

logger = logging.getLogger(__name__)
console = Console()


@dataclass
class SiteContext:
    keywords: str = ""
    description: str = ""


class SEOAgent:
    """
    Human-like SEO agent.
    Give it a URL — it audits, prioritizes, recommends, and remembers.
    """

    def __init__(self):
        self.memory = AgentMemory()
        self.behavior = HumanBehavior()
        self.analyzer = SEOAnalyzer()
        self.advisor = AIAdvisor()
        self.reporter = ReportGenerator()

    def run(
        self,
        site_url: str,
        max_pages: int | None = None,
        save_report: bool = True,
        on_status: Callable[[str], None] | None = None,
        quiet: bool = False,
        site_context: SiteContext | None = None,
    ) -> AuditResult:
        site_url = self._normalize_url(site_url)

        def status(msg: str) -> None:
            if on_status:
                on_status(msg)
            elif not quiet:
                console.print(f"[dim]🤖 {msg}[/dim]")

        if not quiet:
            console.print(Panel.fit(
                f"[bold green]SEO Agent[/bold green]\n"
                f"سایت: [cyan]{site_url}[/cyan]",
                title="شروع کار",
            ))

        history = self.memory.get_history(site_url)
        if history:
            status(f"این سایت رو قبلاً دیدم — آخرین امتیاز: {history[0]['score']}/100")

        status(self.behavior.session_plan(site_url))
        if not quiet:
            self.behavior.pause()

        status(self.behavior.thinking_message())

        try:
            crawler = SiteCrawler(site_url, max_pages=max_pages)
        except Exception as exc:
            logger.error("Failed to initialize crawler for %s: %s", site_url, exc, exc_info=True)
            raise RuntimeError(f"Could not initialize crawl for {site_url}: {exc}") from exc

        if quiet:
            def on_page(page, current, total):
                status(f"Crawling [{current}/{total}]: {page.url[:60]}...")

            pages = crawler.crawl(on_page=on_page)
        else:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console,
            ) as progress:
                task = progress.add_task("Crawling...", total=None)

                def on_page(page, current, total):
                    progress.update(
                        task,
                        description=f"Crawling [{current}/{total}]: {page.url[:60]}...",
                    )

                pages = crawler.crawl(on_page=on_page)
                progress.update(task, description=f"Crawled {len(pages)} pages")

        if not pages:
            logger.warning("No pages crawled for %s", site_url)

        if not quiet:
            self.behavior.pause()
        status("دارم robots.txt و sitemap رو چک می‌کنم...")
        robots_info = crawler.check_robots_txt()
        sitemap_info = crawler.check_sitemap()

        if not quiet:
            self.behavior.pause()
        status("تحلیل SEO در حال انجام...")
        result = self.analyzer.analyze_site(
            site_url, pages, robots_info, sitemap_info
        )

        try:
            audit_id = self.memory.save_audit(result)
        except Exception as exc:
            logger.error("Failed to save audit to database: %s", exc, exc_info=True)
            audit_id = 0
        trend = self.memory.get_score_trend(site_url)

        status("دارم استراتژی SEO رو آماده می‌کنم...")
        if not quiet:
            self.behavior.pause()
        strategy = self.advisor.generate_strategy(result, history, site_context=site_context)
        result.summary = strategy

        if not quiet:
            self._print_results(result, trend, robots_info, sitemap_info)

        if save_report:
            try:
                report_path = self.reporter.save(result, strategy)
                result.report_path = str(report_path)
                if not quiet:
                    console.print(f"\n[green]📄 گزارش ذخیره شد:[/green] {report_path}")
            except OSError as exc:
                logger.error("Failed to save report: %s", exc, exc_info=True)
                if not quiet:
                    console.print(f"\n[red]خطا در ذخیره گزارش:[/red] {exc}")

        if not quiet:
            console.print(f"[dim]Audit ID: {audit_id} | {trend}[/dim]")
        return result

    def _normalize_url(self, url: str) -> str:
        url = url.strip()
        if not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        return url.rstrip("/")

    def _print_results(
        self,
        result: AuditResult,
        trend: str,
        robots_info: dict,
        sitemap_info: dict,
    ) -> None:
        score_color = "green" if result.score >= 70 else "yellow" if result.score >= 40 else "red"

        console.print(Panel(
            f"[bold {score_color}]امتیاز SEO: {result.score}/100[/bold {score_color}]\n"
            f"صفحات crawl شده: {result.pages_crawled}\n"
            f"مشکلات: {len(result.issues)}\n"
            f"اقدامات پیشنهادی: {len(result.actions)}\n"
            f"روند: {trend}\n"
            f"robots.txt: {'✅' if robots_info.get('exists') else '❌'}\n"
            f"sitemap: {'✅' if sitemap_info.get('exists') else '❌'}",
            title="نتیجه Audit",
        ))

        severity_counts = {}
        for issue in result.issues:
            severity_counts[issue.severity.value] = severity_counts.get(issue.severity.value, 0) + 1

        if severity_counts:
            table = Table(title="خلاصه مشکلات")
            table.add_column("Severity", style="bold")
            table.add_column("Count")
            for sev in ["critical", "high", "medium", "low"]:
                if sev in severity_counts:
                    color = {"critical": "red", "high": "yellow", "medium": "blue", "low": "dim"}.get(sev, "")
                    table.add_row(f"[{color}]{sev}[/{color}]", str(severity_counts[sev]))
            console.print(table)

        console.print("\n[bold]🎯 Top Actions:[/bold]")
        for action in result.actions[:8]:
            console.print(self.behavior.format_action(action))
            console.print()

        console.print(Panel(result.summary, title="📋 استراتژی SEO"))

    def show_history(self, site_url: str) -> None:
        site_url = self._normalize_url(site_url)
        history = self.memory.get_history(site_url, limit=10)
        if not history:
            console.print(f"[yellow]هیچ audit قبلی برای {site_url} نیست[/yellow]")
            return

        table = Table(title=f"تاریخچه SEO — {site_url}")
        table.add_column("ID")
        table.add_column("Score")
        table.add_column("Pages")
        table.add_column("Issues")
        table.add_column("Date")
        for h in history:
            table.add_row(
                str(h["id"]), f"{h['score']}/100",
                str(h["pages_crawled"]), str(h["issues_count"]),
                h["created_at"][:10],
            )
        console.print(table)
