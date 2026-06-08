import logging

from seo_agent.config import get_settings
from seo_agent.models import AuditResult

logger = logging.getLogger(__name__)


class AIAdvisor:
    """Optional LLM-powered SEO recommendations."""

    SYSTEM_PROMPT = """You are an expert SEO consultant with 10+ years of experience.
You speak Persian (Farsi) naturally like a human SEO specialist.
You give practical, prioritized advice — not generic tips.
Remember: SEO takes 3-6 months. Be honest about timelines.
Focus on high-impact, low-effort wins first.
Never recommend black-hat tactics (keyword stuffing, link farms, cloaking)."""

    def __init__(self):
        self.settings = get_settings()
        self._client = None

    @property
    def available(self) -> bool:
        return self.settings.has_openai

    def _get_client(self):
        if self._client is None and self.available:
            from openai import OpenAI
            self._client = OpenAI(api_key=self.settings.openai_api_key)
        return self._client

    def generate_strategy(
        self,
        result: AuditResult,
        history: list[dict],
        site_context: "SiteContext | None" = None,
    ) -> str:
        if not self.available:
            return self._fallback_strategy(result)

        client = self._get_client()
        issues_summary = "\n".join(
            f"- [{i.severity.value}] {i.message} ({i.page_url})"
            for i in result.issues[:15]
        )
        actions_summary = "\n".join(
            f"{a.priority}. {a.title}: {a.description}"
            for a in result.actions[:10]
        )
        history_text = ""
        if history:
            history_text = "Audit history:\n" + "\n".join(
                f"- Score {h['score']} ({h['created_at'][:10]})"
                for h in history
            )

        context_text = ""
        if site_context:
            if site_context.keywords:
                context_text += f"Target keywords: {site_context.keywords}\n"
            if site_context.description:
                context_text += f"Site/business description: {site_context.description}\n"

        prompt = f"""Site: {result.site_url}
SEO Score: {result.score}/100
Pages crawled: {result.pages_crawled}

{context_text}
Top issues:
{issues_summary}

Prioritized actions:
{actions_summary}

{history_text}

Write a human-like SEO action plan in Persian for the site owner.
Include:
1. Executive summary (2-3 sentences)
2. Top 5 actions for this week (specific, actionable)
3. Medium-term strategy (1-2 months)
4. Realistic timeline expectations
Keep it conversational, like talking to a client."""

        try:
            response = client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                max_tokens=1500,
            )
            return response.choices[0].message.content or self._fallback_strategy(result)
        except Exception:
            logger.warning(
                "OpenAI strategy generation failed for %s, using fallback",
                result.site_url,
                exc_info=True,
            )
            return self._fallback_strategy(result)

    def suggest_title(self, page_url: str, current_title: str, content_preview: str) -> str:
        if not self.available:
            return f"پیشنهاد: عنوان جذاب 50-60 کاراکتری با keyword اصلی (فعلی: {current_title or 'خالی'})"

        client = self._get_client()
        try:
            response = client.chat.completions.create(
                model=self.settings.openai_model,
                messages=[
                    {"role": "system", "content": self.SYSTEM_PROMPT},
                    {"role": "user", "content": (
                        f"Suggest 3 SEO title tags (50-60 chars) in Persian for:\n"
                        f"URL: {page_url}\nCurrent: {current_title}\n"
                        f"Content preview: {content_preview[:500]}"
                    )},
                ],
                temperature=0.8,
                max_tokens=300,
            )
            return response.choices[0].message.content or ""
        except Exception:
            logger.warning(
                "OpenAI title suggestion failed for %s", page_url, exc_info=True
            )
            return "خطا در تولید پیشنهاد — title دستی بنویسید"

    def _fallback_strategy(self, result: AuditResult) -> str:
        lines = [
            f"## خلاصه SEO برای {result.site_url}",
            f"امتیاز: **{result.score}/100** | صفحات: {result.pages_crawled}",
            "",
            "### اقدامات این هفته:",
        ]
        for action in result.actions[:5]:
            lines.append(f"{action.priority}. **{action.title}**")
            lines.append(f"   → {action.description}")
            lines.append(f"   صفحه: {action.page_url}")
            lines.append("")

        critical = [i for i in result.issues if i.severity.value == "critical"]
        if critical:
            lines.append("### ⚠️ موارد بحرانی (فوری):")
            for issue in critical[:3]:
                lines.append(f"- {issue.message} ({issue.page_url})")

        lines.extend([
            "",
            "### زمان‌بندی واقع‌بینانه:",
            "- هفته 1-2: Fix مشکلات critical و quick wins",
            "- ماه 1-2: بهبود محتوا و technical SEO",
            "- ماه 3-6: نتایج ranking قابل مشاهده",
            "",
            "_نکته: برای پیشنهادات AI-powered، OPENAI_API_KEY را در .env تنظیم کنید._",
        ])
        return "\n".join(lines)
