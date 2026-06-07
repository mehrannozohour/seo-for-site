# SEO Agent

ایجنتی پایتونی که مثل یک SEO specialist انسانی کار می‌کند. فقط URL سایت را بده — بقیه‌اش با agent است.

## قابلیت‌ها

- **Crawl هوشمند** — با respect به robots.txt و delay انسانی
- **Audit کامل** — Technical SEO، On-Page، Content، Performance
- **اولویت‌بندی** — مهم‌ترین مشکلات اول (critical → low)
- **حافظه** — auditهای قبلی را ذخیره و روند را track می‌کند
- **رفتار انسانی** — delay، پیام‌های طبیعی، برنامه‌ریزی session
- **گزارش** — Markdown + JSON در `data/reports/`
- **AI Advisor** (اختیاری) — با OpenAI API استراتژی شخصی‌سازی‌شده

## نصب

```bash
cd seo-for-site
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## استفاده

```bash
# ساده‌ترین حالت — فقط URL بده
python main.py audit example.com

# یا
python main.py --url example.com

# با تنظیمات
python main.py audit example.com --max-pages 30

# تاریخچه auditها
python main.py history example.com

# مشاهده دانش SEO داخلی
python main.py knowledge
```

## Telegram Bot

```bash
# 1. از @BotFather یک bot بساز و token بگیر
# 2. از @userinfobot عدد User ID خودت را بگیر
# 3. در .env تنظیم کن:
#    TELEGRAM_BOT_TOKEN=...
#    TELEGRAM_ALLOWED_USER_IDS=123456789

python main.py bot
```

در bot:
- `/start` — راهنما
- `/audit` — شروع audit (لینک + کلمات کلیدی + توضیح)
- لینک سایت را مستقیم بفرست — audit شروع می‌شود
- `/history example.com` — تاریخچه
- `/cancel` — لغو

## تنظیمات (اختیاری)

فایل `.env` بساز (از `.env.example` کپی کن):

```env
OPENAI_API_KEY=sk-...     # برای پیشنهادات AI
CRAWL_DELAY_SECONDS=1.5   # delay بین requestها (رفتار انسانی)
MAX_PAGES=50              # حداکثر صفحات crawl
```

## خروجی

Agent این کارها را انجام می‌دهد:

1. Crawl سایت (با delay انسانی)
2. چک robots.txt و sitemap
3. تحلیل title، meta، H1، alt text، schema، speed و...
4. اولویت‌بندی اقدامات
5. تولید استراتژی SEO
6. ذخیره گزارش و history

## ساختار پروژه

```
seo-for-site/
├── main.py                 # Entry point
├── src/seo_agent/
│   ├── agent/              # Orchestrator, memory, AI advisor
│   ├── crawler/            # Site crawler
│   ├── analyzer/           # SEO analyzer
│   ├── knowledge/          # SEO knowledge base
│   └── reporting/          # Report generator
├── config/settings.yaml
├── data/                   # Memory DB + reports
└── requirements.txt
```

## نکته مهم

SEO یک ماراتن است، نه sprint. این agent مشکلات را پیدا و اولویت‌بندی می‌کند — ranking در گوگل معمولاً ۳ تا ۶ ماه طول می‌کشد.
