import json
import logging
import random
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

from seo_agent.config import get_settings
from seo_agent.models import AuditResult

logger = logging.getLogger(__name__)


class AgentMemory:
    """Persistent memory so the agent remembers past audits and progress."""

    def __init__(self, db_path: Path | None = None):
        settings = get_settings()
        self.db_path = db_path or settings.data_dir / "agent_memory.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.executescript("""
                    CREATE TABLE IF NOT EXISTS audits (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        site_url TEXT NOT NULL,
                        score REAL,
                        pages_crawled INTEGER,
                        issues_count INTEGER,
                        created_at TEXT NOT NULL
                    );
                    CREATE TABLE IF NOT EXISTS audit_details (
                        audit_id INTEGER,
                        data TEXT NOT NULL,
                        FOREIGN KEY (audit_id) REFERENCES audits(id)
                    );
                    CREATE TABLE IF NOT EXISTS site_notes (
                        site_url TEXT PRIMARY KEY,
                        notes TEXT,
                        last_visit TEXT
                    );
                """)
        except sqlite3.Error as exc:
            logger.error("Failed to initialize database at %s: %s", self.db_path, exc)
            raise

    def save_audit(self, result: AuditResult) -> int:
        now = datetime.now(timezone.utc).isoformat()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                """INSERT INTO audits (site_url, score, pages_crawled, issues_count, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    result.site_url,
                    result.score,
                    result.pages_crawled,
                    len(result.issues),
                    now,
                ),
            )
            audit_id = cursor.lastrowid
            summary = {
                "issues": [
                    {"id": i.id, "severity": i.severity.value, "message": i.message, "url": i.page_url}
                    for i in result.issues[:50]
                ],
                "actions": [
                    {"priority": a.priority, "title": a.title, "description": a.description}
                    for a in result.actions[:20]
                ],
            }
            conn.execute(
                "INSERT INTO audit_details (audit_id, data) VALUES (?, ?)",
                (audit_id, json.dumps(summary, ensure_ascii=False)),
            )
            conn.execute(
                """INSERT INTO site_notes (site_url, notes, last_visit) VALUES (?, ?, ?)
                   ON CONFLICT(site_url) DO UPDATE SET last_visit=excluded.last_visit""",
                (result.site_url, "", now),
            )
            if audit_id is None:
                logger.error("INSERT returned no lastrowid for audit of %s", result.site_url)
                return 0
            return audit_id

    def get_history(self, site_url: str, limit: int = 5) -> list[dict]:
        try:
            with sqlite3.connect(self.db_path) as conn:
                rows = conn.execute(
                    """SELECT id, score, pages_crawled, issues_count, created_at
                       FROM audits WHERE site_url = ? ORDER BY created_at DESC LIMIT ?""",
                    (site_url, limit),
                ).fetchall()
        except sqlite3.Error as exc:
            logger.error("Failed to read audit history for %s: %s", site_url, exc)
            return []
        return [
            {
                "id": r[0],
                "score": r[1],
                "pages_crawled": r[2],
                "issues_count": r[3],
                "created_at": r[4],
            }
            for r in rows
        ]

    def get_score_trend(self, site_url: str) -> str:
        history = self.get_history(site_url, limit=2)
        if len(history) < 2:
            return "اولین audit"
        prev, curr = history[1]["score"], history[0]["score"]
        diff = curr - prev
        if diff > 0:
            return f"بهبود {diff:.1f} امتیاز نسبت به audit قبلی"
        if diff < 0:
            return f"افت {abs(diff):.1f} امتیاز نسبت به audit قبلی"
        return "بدون تغییر نسبت به audit قبلی"


class HumanBehavior:
    """Simulates human-like pacing and communication."""

    THINKING_MESSAGES = [
        "دارم سایت رو بررسی می‌کنم...",
        "صفحات رو یکی یکی crawl می‌کنم، مثل یه SEO specialist واقعی",
        "دارم meta tagها و headingها رو تحلیل می‌کنم",
        "الان مشکلات فنی رو پیدا می‌کنم",
        "دارم اولویت‌بندی می‌کنم — مهم‌ترین‌ها اول",
        "تقریباً تموم شد، دارم گزارش نهایی رو آماده می‌کنم",
    ]

    ACTION_INTROS = [
        "اول باید این رو fix کنیم چون خیلی مهمه:",
        "یه quick win پیدا کردم:",
        "این مورد رو توصیه می‌کنم:",
        "برای بهبود رتبه، این کار رو بکن:",
    ]

    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0):
        self.min_delay = min_delay
        self.max_delay = max_delay

    def pause(self, reason: str = "") -> None:
        delay = random.uniform(self.min_delay, self.max_delay)
        time.sleep(delay)

    def thinking_message(self) -> str:
        return random.choice(self.THINKING_MESSAGES)

    def action_intro(self) -> str:
        return random.choice(self.ACTION_INTROS)

    def format_action(self, action) -> str:
        intro = self.action_intro()
        return (
            f"{intro}\n"
            f"  [{action.priority}] {action.title}\n"
            f"  صفحه: {action.page_url}\n"
            f"  اقدام: {action.description}\n"
            f"  تلاش: {action.effort} | تأثیر: {action.impact}"
        )

    def session_plan(self, site_url: str, max_actions: int = 10) -> str:
        return (
            f"برنامه امروز برای {site_url}:\n"
            f"  1. Audit کامل سایت\n"
            f"  2. شناسایی {max_actions} اقدام اولویت‌دار\n"
            f"  3. Quick wins (title, meta, alt text)\n"
            f"  4. گزارش و ذخیره در حافظه\n"
            f"  (SEO مثل ماراتنه، نه sprint — صبور باش!)"
        )
