"""CLI for SEO Agent."""

import sys
from pathlib import Path

import typer
from rich.console import Console

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from seo_agent.agent.orchestrator import SEOAgent
from seo_agent.knowledge.seo_knowledge import get_knowledge_summary

app = typer.Typer(
    name="seo-agent",
    help="🤖 SEO Agent — Human-like SEO automation. Just give it a URL.",
    add_completion=False,
)
console = Console()


@app.command()
def bot():
    """Start Telegram bot."""
    from seo_agent.integrations.telegram.bot import run_bot
    run_bot()


@app.command()
def audit(
    url: str = typer.Argument(..., help="Website URL (e.g. example.com)"),
    max_pages: int = typer.Option(50, "--max-pages", "-m", help="Max pages to crawl"),
    no_report: bool = typer.Option(False, "--no-report", help="Skip saving report file"),
):
    """Run full SEO audit on a website."""
    agent = SEOAgent()
    agent.run(url, max_pages=max_pages, save_report=not no_report)


@app.command()
def history(
    url: str = typer.Argument(..., help="Website URL"),
):
    """Show audit history for a site."""
    agent = SEOAgent()
    agent.show_history(url)


@app.command()
def knowledge():
    """Show embedded SEO knowledge base."""
    console.print(get_knowledge_summary())


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    url: str = typer.Option(None, "--url", "-u", help="Quick audit: just pass URL"),
):
    """SEO Agent — give it a site, it does the rest."""
    if ctx.invoked_subcommand is None:
        if url:
            agent = SEOAgent()
            agent.run(url)
        else:
            console.print(ctx.get_help())


if __name__ == "__main__":
    app()
