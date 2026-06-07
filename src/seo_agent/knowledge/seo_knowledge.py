"""
Comprehensive SEO knowledge base embedded in the agent.
Covers technical, on-page, content, and off-page SEO best practices.
"""

SEO_KNOWLEDGE = {
    "technical_seo": {
        "title": "سئو فنی (Technical SEO)",
        "rules": [
            {
                "id": "https",
                "check": "سایت باید HTTPS باشد",
                "why": "گوگل HTTPS را سیگنال رتبه‌بندی می‌داند و کاربران به سایت امن اعتماد می‌کنند.",
                "fix": "گوگل SSL/TLS certificate نصب کنید و HTTP را به HTTPS ریدایرکت کنید.",
            },
            {
                "id": "robots_txt",
                "check": "فایل robots.txt باید وجود داشته باشد و صفحات مهم block نشوند",
                "why": "به کراولرها می‌گوید کدام صفحات را index کنند.",
                "fix": "robots.txt در root سایت بسازید و Disallow برای صفحات مهم نگذارید.",
            },
            {
                "id": "sitemap",
                "check": "XML Sitemap باید وجود داشته باشد",
                "why": "به گوگل کمک می‌کند همه صفحات را پیدا و index کند.",
                "fix": "sitemap.xml بسازید و در Search Console ثبت کنید.",
            },
            {
                "id": "canonical",
                "check": "هر صفحه باید canonical tag داشته باشد",
                "why": "از duplicate content جلوگیری می‌کند.",
                "fix": "<link rel='canonical' href='URL'> در head اضافه کنید.",
            },
            {
                "id": "mobile_friendly",
                "check": "سایت باید mobile-friendly باشد",
                "why": "گوگل mobile-first indexing دارد.",
                "fix": "responsive design، viewport meta tag، و تست Mobile-Friendly.",
            },
            {
                "id": "page_speed",
                "check": "Core Web Vitals (LCP, FID, CLS) باید در محدوده سبز باشند",
                "why": "سرعت صفحه مستقیم روی رتبه و UX تأثیر دارد.",
                "fix": "بهینه‌سازی تصاویر، lazy loading، CDN، minify CSS/JS.",
            },
            {
                "id": "status_codes",
                "check": "صفحات مهم باید 200 برگردانند، نه 404 یا 500",
                "why": "خطاهای HTTP indexability را خراب می‌کنند.",
                "fix": "لینک‌های شکسته را fix کنید، redirect 301 برای URLهای قدیمی.",
            },
            {
                "id": "structured_data",
                "check": "Schema.org JSON-LD برای نوع محتوا",
                "why": "Rich snippets در SERP و CTR بالاتر.",
                "fix": "Article, Product, FAQ, Organization schema اضافه کنید.",
            },
        ],
    },
    "on_page_seo": {
        "title": "سئو On-Page",
        "rules": [
            {
                "id": "title_tag",
                "check": "Title tag: 50-60 کاراکتر، شامل keyword اصلی",
                "why": "مهم‌ترین on-page factor برای رتبه و CTR.",
                "fix": "عنوان منحصربفرد، keyword در ابتدا، برند در انتها.",
            },
            {
                "id": "meta_description",
                "check": "Meta description: 150-160 کاراکتر، دعوت به کلیک",
                "why": "مستقیم روی CTR در SERP تأثیر دارد.",
                "fix": "خلاصه جذاب با CTA و keyword طبیعی.",
            },
            {
                "id": "h1",
                "check": "یک H1 منحصربفرد در هر صفحه",
                "why": "ساختار محتوا و topic relevance.",
                "fix": "H1 شامل keyword اصلی، فقط یک عدد در صفحه.",
            },
            {
                "id": "heading_hierarchy",
                "check": "H2-H6 به ترتیب منطقی",
                "why": "خوانایی و semantic structure.",
                "fix": "H2 برای بخش‌ها، H3 برای زیربخش‌ها.",
            },
            {
                "id": "image_alt",
                "check": "همه تصاویر alt text توصیفی دارند",
                "why": "accessibility + image search + context برای گوگل.",
                "fix": "alt توصیفی با keyword طبیعی، نه keyword stuffing.",
            },
            {
                "id": "internal_links",
                "check": "لینک داخلی بین صفحات مرتبط",
                "why": "PageRank flow و crawlability.",
                "fix": "anchor text طبیعی به صفحات pillar و related content.",
            },
            {
                "id": "url_structure",
                "check": "URL کوتاه، readable، شامل keyword",
                "why": "UX و relevance signal.",
                "fix": "/category/keyword-slug نه /p?id=12345.",
            },
            {
                "id": "noindex",
                "check": "صفحات مهم noindex نباشند",
                "why": "noindex = گوگل index نمی‌کند.",
                "fix": "noindex فقط برای admin، thank-you، duplicate pages.",
            },
        ],
    },
    "content_seo": {
        "title": "سئو محتوا",
        "rules": [
            {
                "id": "content_length",
                "check": "محتوای کافی برای intent (معمولاً 800+ کلمه برای blog)",
                "why": "Thin content رتبه نمی‌گیرد.",
                "fix": "عمق بدهید: FAQ، examples، data، expert insights.",
            },
            {
                "id": "keyword_intent",
                "check": "محتوا search intent را پوشش دهد",
                "why": "گوگل intent matching را reward می‌کند.",
                "fix": "informational vs transactional vs navigational را تشخیص دهید.",
            },
            {
                "id": "eeat",
                "check": "E-E-A-T: Experience, Expertise, Authoritativeness, Trust",
                "why": "به‌خصوص YMYL topics.",
                "fix": "author bio، citations، about page، contact، reviews.",
            },
            {
                "id": "freshness",
                "check": "محتوا به‌روز باشد",
                "why": "Freshness signal برای time-sensitive queries.",
                "fix": "dateModified، periodic updates، changelog.",
            },
            {
                "id": "readability",
                "check": "خوانایی بالا: پارagraph کوتاه، bullet points",
                "why": "Dwell time و bounce rate.",
                "fix": "زیر 300 کلمه per paragraph، headings، lists.",
            },
        ],
    },
    "off_page_seo": {
        "title": "سئو Off-Page",
        "rules": [
            {
                "id": "backlinks",
                "check": "backlink از سایت‌های معتبر و relevant",
                "why": "مهم‌ترین off-page ranking factor.",
                "fix": "guest post، digital PR، broken link building، resource pages.",
            },
            {
                "id": "brand_mentions",
                "check": "brand mentions و citations",
                "why": "entity recognition و trust.",
                "fix": "directory listings، press releases، social profiles.",
            },
            {
                "id": "local_seo",
                "check": "Google Business Profile برای local",
                "why": "Local pack و map rankings.",
                "fix": "NAP consistency، reviews، local schema.",
            },
        ],
    },
    "google_ranking_factors": {
        "title": "فاکتورهای رتبه‌بندی گوگل (2024-2026)",
        "factors": [
            "Content quality & relevance to query",
            "Backlinks (quality > quantity)",
            "Page experience (Core Web Vitals)",
            "Mobile-friendliness",
            "HTTPS security",
            "E-E-A-T signals",
            "User engagement (CTR, dwell time - indirect)",
            "Site architecture & internal linking",
            "Structured data",
            "Freshness (for applicable queries)",
        ],
    },
    "human_seo_workflow": {
        "title": "جریان کاری SEO انسانی",
        "steps": [
            "1. Audit اولیه: crawl، technical check، on-page review",
            "2. اولویت‌بندی: critical fixes اول (indexability، broken pages)",
            "3. Quick wins: title/meta، alt text، internal links",
            "4. Content strategy: keyword research، gap analysis",
            "5. Technical improvements: speed، schema، sitemap",
            "6. Off-page: link building تدریجی (نه spam)",
            "7. Monitor: Search Console، rankings، iterate",
            "8. صبر: SEO 3-6 ماه طول می‌کشد، نه overnight",
        ],
    },
}


def get_rule_by_id(rule_id: str) -> dict | None:
    for category in SEO_KNOWLEDGE.values():
        if "rules" in category:
            for rule in category["rules"]:
                if rule["id"] == rule_id:
                    return rule
    return None


def get_all_rules() -> list[dict]:
    rules = []
    for category in SEO_KNOWLEDGE.values():
        if "rules" in category:
            rules.extend(category["rules"])
    return rules


def get_knowledge_summary() -> str:
    lines = ["# SEO Knowledge Base\n"]
    for key, section in SEO_KNOWLEDGE.items():
        lines.append(f"## {section.get('title', key)}")
        if "rules" in section:
            for rule in section["rules"]:
                lines.append(f"- **{rule['check']}**: {rule['why']}")
        elif "factors" in section:
            for factor in section["factors"]:
                lines.append(f"- {factor}")
        elif "steps" in section:
            for step in section["steps"]:
                lines.append(f"- {step}")
        lines.append("")
    return "\n".join(lines)
