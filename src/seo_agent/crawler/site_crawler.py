import re
import time
import random
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from seo_agent.config import get_settings
from seo_agent.models import PageData
from seo_agent.utils import normalize_url


class SiteCrawler:
    def __init__(self, base_url: str, max_pages: int | None = None):
        settings = get_settings()
        self.base_url = base_url.rstrip("/")
        parsed = urlparse(self.base_url)
        self.domain = parsed.netloc
        self.scheme = parsed.scheme or "https"
        self.max_pages = max_pages or settings.max_pages
        self.timeout = settings.request_timeout
        self.delay = settings.crawl_delay_seconds
        self.respect_robots = True
        self.user_agent = (
            "Mozilla/5.0 (compatible; SEOAgent/1.0; +https://github.com/seo-agent)"
        )
        self._robots: RobotFileParser | None = None
        self._visited: set[str] = set()
        self._pages: list[PageData] = []

    def _human_delay(self) -> None:
        jitter = random.uniform(0.3, 1.0)
        time.sleep(self.delay + jitter)

    def _load_robots(self) -> None:
        robots_url = f"{self.scheme}://{self.domain}/robots.txt"
        self._robots = RobotFileParser()
        try:
            self._robots.set_url(robots_url)
            self._robots.read()
        except Exception:
            self._robots = None

    def _can_fetch(self, url: str) -> bool:
        if not self.respect_robots or not self._robots:
            return True
        try:
            return self._robots.can_fetch(self.user_agent, url)
        except Exception:
            return True

    @staticmethod
    def _normalize_url(url: str) -> str:
        return normalize_url(url)

    def _is_internal(self, url: str) -> bool:
        parsed = urlparse(url)
        return parsed.netloc == self.domain or parsed.netloc == ""

    def _classify_links(
        self, soup: BeautifulSoup, current_url: str,
    ) -> tuple[list[str], list[str]]:
        """Split all <a> links into (internal, external) lists."""
        internal: list[str] = []
        external: list[str] = []
        for tag in soup.find_all("a", href=True):
            href = tag["href"].strip()
            if href.startswith(("#", "mailto:", "tel:", "javascript:")):
                continue
            absolute = urljoin(current_url, href)
            if self._is_internal(absolute):
                internal.append(absolute)
            else:
                external.append(absolute)
        return internal, external

    def _parse_page(self, url: str, html: str, status: int, load_ms: float) -> PageData:
        soup = BeautifulSoup(html, "lxml")
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        meta_desc = ""
        meta_tag = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
        if meta_tag and meta_tag.get("content"):
            meta_desc = meta_tag["content"].strip()

        robots_meta = ""
        robots_tag = soup.find("meta", attrs={"name": re.compile(r"robots", re.I)})
        if robots_tag and robots_tag.get("content"):
            robots_meta = robots_tag["content"].strip()

        canonical = ""
        canon_tag = soup.find("link", rel="canonical")
        if canon_tag and canon_tag.get("href"):
            canonical = urljoin(url, canon_tag["href"])

        h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
        h2s = [h.get_text(strip=True) for h in soup.find_all("h2")]
        headings = {}
        for level in range(1, 7):
            tag = f"h{level}"
            headings[tag] = [h.get_text(strip=True) for h in soup.find_all(tag)]

        og_tags = {}
        for meta in soup.find_all("meta"):
            prop = meta.get("property", "") or meta.get("name", "")
            if prop.startswith("og:") or prop.startswith("twitter:"):
                og_tags[prop] = meta.get("content", "")

        images = []
        for img in soup.find_all("img"):
            images.append({
                "src": urljoin(url, img.get("src", "")),
                "alt": img.get("alt", ""),
            })

        internal_links, external_links = self._classify_links(soup, url)

        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        content_text = soup.get_text(separator=" ", strip=True)
        word_count = len(content_text.split())

        schema_types = []
        for script in BeautifulSoup(html, "lxml").find_all("script", type="application/ld+json"):
            text = script.string or ""
            for match in re.finditer(r'"@type"\s*:\s*"([^"]+)"', text):
                schema_types.append(match.group(1))

        return PageData(
            url=url,
            status_code=status,
            title=title,
            meta_description=meta_desc,
            h1=h1s,
            h2=h2s,
            headings=headings,
            canonical=canonical,
            robots_meta=robots_meta,
            og_tags=og_tags,
            images=images,
            internal_links=list(set(internal_links)),
            external_links=list(set(external_links)),
            word_count=word_count,
            schema_types=list(set(schema_types)),
            load_time_ms=load_ms,
            html_size_bytes=len(html.encode("utf-8")),
            has_https=url.startswith("https"),
            content_text=content_text[:5000],
        )

    def crawl(self, on_page=None) -> list[PageData]:
        self._load_robots()
        queue = [self.base_url]
        self._visited = set()
        self._pages = []

        with self._make_client() as client:
            while queue and len(self._pages) < self.max_pages:
                url = queue.pop(0)
                normalized = self._normalize_url(url)

                if normalized in self._visited:
                    continue
                if not self._can_fetch(normalized):
                    continue

                self._visited.add(normalized)
                self._human_delay()

                try:
                    start = time.perf_counter()
                    response = client.get(normalized)
                    load_ms = (time.perf_counter() - start) * 1000

                    if "text/html" not in response.headers.get("content-type", ""):
                        continue

                    page = self._parse_page(
                        normalized, response.text, response.status_code, load_ms
                    )
                    self._pages.append(page)

                    if on_page:
                        on_page(page, len(self._pages), self.max_pages)

                    if response.status_code == 200:
                        new_internal, _ = self._classify_links(
                            BeautifulSoup(response.text, "lxml"), normalized
                        )
                        for link in new_internal:
                            norm_link = self._normalize_url(link)
                            if norm_link not in self._visited and norm_link not in queue:
                                queue.append(norm_link)

                except Exception:
                    self._pages.append(
                        PageData(url=normalized, status_code=0)
                    )

        return self._pages

    def _make_client(self, timeout: int | None = None) -> httpx.Client:
        return httpx.Client(
            headers={"User-Agent": self.user_agent},
            follow_redirects=True,
            timeout=timeout or self.timeout,
            verify=True,
        )

    def check_robots_txt(self) -> dict:
        robots_url = f"{self.scheme}://{self.domain}/robots.txt"
        try:
            with self._make_client(timeout=10) as client:
                resp = client.get(robots_url)
                return {
                    "exists": resp.status_code == 200,
                    "url": robots_url,
                    "content": resp.text[:2000] if resp.status_code == 200 else "",
                }
        except Exception:
            return {"exists": False, "url": robots_url, "content": ""}

    def check_sitemap(self) -> dict:
        candidates = [
            f"{self.scheme}://{self.domain}/sitemap.xml",
            f"{self.scheme}://{self.domain}/sitemap_index.xml",
        ]
        try:
            with self._make_client(timeout=10) as client:
                for url in candidates:
                    try:
                        resp = client.get(url)
                        if resp.status_code == 200 and "xml" in resp.headers.get("content-type", ""):
                            url_count = resp.text.count("<loc>")
                            return {"exists": True, "url": url, "url_count": url_count}
                    except Exception:
                        continue
        except Exception:
            pass
        return {"exists": False, "url": candidates[0], "url_count": 0}
