import asyncio
import logging
import re
from dataclasses import dataclass

from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from seo_agent.agent.memory import AgentMemory
from seo_agent.agent.orchestrator import SEOAgent, SiteContext
from seo_agent.config import get_settings
from seo_agent.integrations.telegram.formatter import (
    format_audit_summary,
    format_strategy,
    split_message,
)

logger = logging.getLogger(__name__)

(
    ASK_URL,
    ASK_KEYWORDS,
    ASK_DESCRIPTION,
    ASK_MAX_PAGES,
    CONFIRM,
) = range(5)

SKIP = "⏭ رد کردن"
CANCEL = "❌ لغو"
CONFIRM_YES = "✅ شروع Audit"
CONFIRM_NO = "🔁 از اول"

KEYBOARD_SKIP = ReplyKeyboardMarkup([[SKIP], [CANCEL]], resize_keyboard=True)
KEYBOARD_CONFIRM = ReplyKeyboardMarkup(
    [[CONFIRM_YES, CONFIRM_NO], [CANCEL]],
    resize_keyboard=True,
)


@dataclass
class AuditSession:
    url: str = ""
    keywords: str = ""
    description: str = ""
    max_pages: int = 30


def _is_authorized(user_id: int) -> bool:
    settings = get_settings()
    allowed = settings.allowed_telegram_user_ids
    if not allowed:
        return True
    return user_id in allowed


def _normalize_url(text: str) -> str | None:
    text = text.strip()
    if not text:
        return None
    if text.startswith(("http://", "https://")):
        return text.rstrip("/")
    if re.match(r"^[\w.-]+\.[a-z]{2,}", text, re.I):
        return f"https://{text.rstrip('/')}"
    return None


async def _reply(update: Update, text: str, **kwargs) -> None:
    if update.message:
        await update.message.reply_text(text, **kwargs)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user:
        return ConversationHandler.END

    settings = get_settings()
    if not _is_authorized(user.id):
        await _reply(
            update,
            f"⛔ دسترسی ندارید.\n\n"
            f"User ID شما: `{user.id}`\n"
            f"این ID را در `.env` قرار دهید:\n"
            f"`TELEGRAM_ALLOWED_USER_IDS={user.id}`",
            parse_mode="Markdown",
        )
        return ConversationHandler.END

    if not settings.allowed_telegram_user_ids:
        await _reply(
            update,
            f"👋 سلام {user.first_name}!\n\n"
            f"⚠️ هنوز TELEGRAM_ALLOWED_USER_IDS تنظیم نشده.\n"
            f"User ID شما: `{user.id}`\n\n"
            f"برای امنیت، این ID را در `.env` بگذارید و bot را restart کنید.\n\n"
            f"فعلاً می‌توانید از bot استفاده کنید.\n"
            f"دستور `/audit` را بزنید یا لینک سایت را بفرستید.",
            parse_mode="Markdown",
        )
    else:
        await _reply(
            update,
            f"👋 سلام {user.first_name}!\n\n"
            "من SEO Agent هستم — سایتت را audit می‌کنم و برای بهبود رتبه در گوگل راهنمایی می‌دهم.\n\n"
            "🔹 `/audit` — شروع audit جدید\n"
            "🔹 `/history` — تاریخچه audit\n"
            "🔹 `/cancel` — لغو",
        )
    return ConversationHandler.END


async def audit_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user = update.effective_user
    if not user or not _is_authorized(user.id):
        await _reply(update, "⛔ دسترسی ندارید.")
        return ConversationHandler.END

    context.user_data["session"] = AuditSession()
    await _reply(
        update,
        "🔗 **لینک سایت** را بفرستید:\n"
        "مثال: `example.com` یا `https://example.com`",
        parse_mode="Markdown",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ASK_URL


async def receive_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if text == CANCEL:
        return await cancel(update, context)

    url = _normalize_url(text)
    if not url:
        await _reply(update, "❌ لینک معتبر نیست. دوباره بفرستید.")
        return ASK_URL

    session: AuditSession = context.user_data.get("session", AuditSession())
    session.url = url
    context.user_data["session"] = session

    await _reply(
        update,
        "🎯 **کلمات کلیدی هدف** چیست؟\n"
        "مثال: `خرید کفش، کفش ورزشی`\n\n"
        "اگر نمی‌دانید، «⏭ رد کردن» را بزنید.",
        parse_mode="Markdown",
        reply_markup=KEYBOARD_SKIP,
    )
    return ASK_KEYWORDS


async def receive_keywords(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if text == CANCEL:
        return await cancel(update, context)

    session: AuditSession = context.user_data.get("session", AuditSession())
    if text != SKIP:
        session.keywords = text
    context.user_data["session"] = session

    await _reply(
        update,
        "📝 **توضیح کوتاه درباره سایت/کسب‌وکار:**\n"
        "مثال: فروشگاه آنلاین کفش ورزشی در تهران\n\n"
        "یا «⏭ رد کردن»",
        reply_markup=KEYBOARD_SKIP,
    )
    return ASK_DESCRIPTION


async def receive_description(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if text == CANCEL:
        return await cancel(update, context)

    session: AuditSession = context.user_data.get("session", AuditSession())
    if text != SKIP:
        session.description = text
    context.user_data["session"] = session

    await _reply(
        update,
        "📄 **حداکثر چند صفحه crawl شود؟**\n"
        "عدد بفرستید (پیش‌فرض: 30) یا «⏭ رد کردن»",
        reply_markup=KEYBOARD_SKIP,
    )
    return ASK_MAX_PAGES


async def receive_max_pages(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if text == CANCEL:
        return await cancel(update, context)

    session: AuditSession = context.user_data.get("session", AuditSession())
    if text != SKIP:
        if not text.isdigit() or int(text) < 1 or int(text) > 100:
            await _reply(update, "❌ عدد بین 1 تا 100 بفرستید.")
            return ASK_MAX_PAGES
        session.max_pages = int(text)
    context.user_data["session"] = session

    summary_lines = [
        "📋 **خلاصه درخواست:**",
        f"🌐 سایت: {session.url}",
        f"🎯 کلمات کلیدی: {session.keywords or '—'}",
        f"📝 توضیح: {session.description or '—'}",
        f"📄 max pages: {session.max_pages}",
        "",
        "شروع کنم؟",
    ]
    await _reply(
        update,
        "\n".join(summary_lines),
        parse_mode="Markdown",
        reply_markup=KEYBOARD_CONFIRM,
    )
    return CONFIRM


async def confirm_audit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    text = (update.message.text or "").strip()
    if text == CANCEL or text == CONFIRM_NO:
        return await audit_start(update, context)

    if text != CONFIRM_YES:
        await _reply(update, "لطفاً «✅ شروع Audit» یا «❌ لغو» را بزنید.", reply_markup=KEYBOARD_CONFIRM)
        return CONFIRM

    session: AuditSession = context.user_data.get("session")
    if not session or not session.url:
        await _reply(update, "خطا — دوباره `/audit` بزنید.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

    await _reply(
        update,
        "🚀 Audit شروع شد — چند دقیقه طول می‌کشد.\n"
        "پیشرفت را همین‌جا می‌فرستم...",
        reply_markup=ReplyKeyboardRemove(),
    )

    asyncio.create_task(_run_audit(update, context, session))
    context.user_data.pop("session", None)
    return ConversationHandler.END


async def _run_audit(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    session: AuditSession,
) -> None:
    chat_id = update.effective_chat.id
    status_msg = await context.bot.send_message(chat_id, "⏳ در حال آماده‌سازی...")

    loop = asyncio.get_running_loop()
    last_status = ""

    def on_status(msg: str) -> None:
        nonlocal last_status
        if msg != last_status:
            last_status = msg
            asyncio.run_coroutine_threadsafe(
                _safe_edit(status_msg, f"🤖 {msg}"),
                loop,
            )

    try:
        agent = SEOAgent()
        site_context = SiteContext(
            keywords=session.keywords,
            description=session.description,
        )

        result = await asyncio.to_thread(
            agent.run,
            session.url,
            max_pages=session.max_pages,
            save_report=True,
            on_status=on_status,
            quiet=True,
            site_context=site_context,
        )

        memory = AgentMemory()
        trend = memory.get_score_trend(session.url)

        await _safe_edit(status_msg, "✅ Audit تمام شد!")
        summary = format_audit_summary(result, trend)
        for chunk in split_message(summary):
            await context.bot.send_message(chat_id, chunk)

        strategy = format_strategy(result)
        if strategy:
            for chunk in split_message(strategy):
                await context.bot.send_message(chat_id, chunk)

        if result.report_path:
            with open(result.report_path, "rb") as f:
                await context.bot.send_document(
                    chat_id,
                    document=f,
                    filename=result.report_path.split("/")[-1].split("\\")[-1],
                    caption="📄 گزارش کامل SEO",
                )

    except Exception as exc:
        logger.exception("Audit failed")
        await context.bot.send_message(chat_id, f"❌ خطا در audit:\n{exc}")


async def _safe_edit(message, text: str) -> None:
    try:
        await message.edit_text(text[:4000])
    except Exception:
        logger.debug("Failed to edit Telegram message", exc_info=True)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    context.user_data.pop("session", None)
    await _reply(update, "لغو شد.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END


async def history_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not user or not _is_authorized(user.id):
        await _reply(update, "⛔ دسترسی ندارید.")
        return

    args = context.args
    if not args:
        await _reply(update, "استفاده: `/history example.com`", parse_mode="Markdown")
        return

    url = _normalize_url(args[0])
    if not url:
        await _reply(update, "❌ URL نامعتبر")
        return

    memory = AgentMemory()
    history = memory.get_history(url, limit=5)
    if not history:
        await _reply(update, f"هیچ audit قبلی برای {url} نیست.")
        return

    lines = [f"📊 تاریخچه SEO — {url}", ""]
    for h in history:
        lines.append(
            f"#{h['id']} | {h['score']}/100 | {h['pages_crawled']} pages | "
            f"{h['issues_count']} issues | {h['created_at'][:10]}"
        )
    await _reply(update, "\n".join(lines))


async def quick_url(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """Start audit when user sends a URL directly."""
    if context.user_data.get("session"):
        return ASK_URL

    text = (update.message.text or "").strip()
    url = _normalize_url(text)
    if not url:
        return ConversationHandler.END

    user = update.effective_user
    if not user or not _is_authorized(user.id):
        await _reply(update, "⛔ دسترسی ندارید.")
        return ConversationHandler.END

    context.user_data["session"] = AuditSession(url=url)
    await _reply(
        update,
        f"✅ سایت: `{url}`\n\n"
        "🎯 **کلمات کلیدی هدف** چیست؟ (یا «⏭ رد کردن»)",
        parse_mode="Markdown",
        reply_markup=KEYBOARD_SKIP,
    )
    return ASK_KEYWORDS


def build_application() -> Application:
    settings = get_settings()
    if not settings.has_telegram:
        raise RuntimeError("TELEGRAM_BOT_TOKEN در .env تنظیم نشده")

    app = Application.builder().token(settings.telegram_bot_token).build()

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("audit", audit_start),
            MessageHandler(
                filters.TEXT & filters.Regex(r"^[\w.-]+\.[a-z]{2,}|^https?://"),
                quick_url,
            ),
        ],
        states={
            ASK_URL: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_url)],
            ASK_KEYWORDS: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_keywords)],
            ASK_DESCRIPTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_description)],
            ASK_MAX_PAGES: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_max_pages)],
            CONFIRM: [MessageHandler(filters.TEXT & ~filters.COMMAND, confirm_audit)],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
        allow_reentry=True,
    )

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("history", history_cmd))
    app.add_handler(conv)
    return app


def run_bot() -> None:
    logging.basicConfig(
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        level=logging.INFO,
    )
    app = build_application()
    logger.info("Telegram bot starting...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)
