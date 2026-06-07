from seo_agent.models import AuditResult, Severity


def split_message(text: str, limit: int = 4000) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current = ""
    for line in text.splitlines(keepends=True):
        if len(current) + len(line) > limit:
            if current:
                chunks.append(current.rstrip())
            current = line
        else:
            current += line
    if current.strip():
        chunks.append(current.rstrip())
    return chunks or [text[:limit]]


def format_audit_summary(result: AuditResult, trend: str = "") -> str:
    score_emoji = "🟢" if result.score >= 70 else "🟡" if result.score >= 40 else "🔴"

    severity_counts: dict[str, int] = {}
    for issue in result.issues:
        severity_counts[issue.severity.value] = severity_counts.get(issue.severity.value, 0) + 1

    lines = [
        f"{score_emoji} نتیجه SEO Audit",
        "",
        f"🌐 سایت: {result.site_url}",
        f"📊 امتیاز: {result.score}/100",
        f"📄 صفحات بررسی‌شده: {result.pages_crawled}",
        f"⚠️ مشکلات: {len(result.issues)}",
    ]
    if trend:
        lines.append(f"📈 روند: {trend}")

    if severity_counts:
        lines.append("")
        lines.append("خلاصه مشکلات:")
        labels = {
            "critical": "🔴 بحرانی",
            "high": "🟠 مهم",
            "medium": "🔵 متوسط",
            "low": "⚪ کم",
        }
        for key, label in labels.items():
            if key in severity_counts:
                lines.append(f"  {label}: {severity_counts[key]}")

    critical = [i for i in result.issues if i.severity == Severity.CRITICAL][:5]
    if critical:
        lines.extend(["", "موارد فوری:"])
        for issue in critical:
            lines.append(f"• {issue.message}")
            lines.append(f"  ↳ {issue.page_url[:80]}")

    if result.actions:
        lines.extend(["", "۵ اقدام اولویت‌دار:"])
        for action in result.actions[:5]:
            lines.append(f"{action.priority}. {action.title}")
            lines.append(f"   → {action.description[:120]}")

    return "\n".join(lines)


def format_strategy(result: AuditResult) -> str:
    if not result.summary:
        return ""
    return "📋 استراتژی SEO\n\n" + result.summary
