import hashlib
import re
import unicodedata
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urldefrag, urljoin, urlparse, urlunparse

import scrapy
from scrapy.exceptions import CloseSpider

from vietjack_crawler.items import RawHtmlItem


HTML_CONTENT_TYPES = ("text/html", "application/xhtml+xml")

DEFAULT_SEED_URL = "https://vietjack.com/series/index.jsp"

LONG_TEXT_SEED_URLS = (
    DEFAULT_SEED_URL,
    "https://vietjack.com/series/lop-1.jsp",
    "https://vietjack.com/series/lop-2.jsp",
    "https://vietjack.com/series/lop-3.jsp",
    "https://vietjack.com/series/lop-4.jsp",
    "https://vietjack.com/series/lop-5.jsp",
    "https://vietjack.com/series/lop-6.jsp",
    "https://vietjack.com/series/lop-7.jsp",
    "https://vietjack.com/series/lop-8.jsp",
    "https://vietjack.com/series/lop-9.jsp",
    "https://vietjack.com/series/lop-10.jsp",
    "https://vietjack.com/series/lop-11.jsp",
    "https://vietjack.com/series/lop-12.jsp",
    "https://vietjack.com/series/mon-toan.jsp",
    "https://vietjack.com/series/mon-tieng-viet.jsp",
    "https://vietjack.com/series/soan-van.jsp",
    "https://vietjack.com/series/mon-tieng-anh.jsp",
    "https://vietjack.com/series/mon-vat-li.jsp",
    "https://vietjack.com/series/mon-hoa-hoc.jsp",
    "https://vietjack.com/series/mon-sinh-hoc.jsp",
    "https://vietjack.com/series/mon-lich-su.jsp",
    "https://vietjack.com/series/mon-dia-li.jsp",
    "https://vietjack.com/series/mon-gdcd.jsp",
    "https://vietjack.com/series/mon-dao-duc.jsp",
    "https://vietjack.com/series/mon-tin-hoc.jsp",
    "https://vietjack.com/series/mon-cong-nghe.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-6/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-6-kn/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-6-ct/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-6-cd/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-7-kn/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-7-ct/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-7-cd/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-8-kn/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-8-ct/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-8-cd/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-9-kn/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-9-ct/index.jsp",
    "https://vietjack.com/khoa-hoc-tu-nhien-9-cd/index.jsp",
    "https://vietjack.com/lich-su-va-dia-li-4/index.jsp",
    "https://vietjack.com/lich-su-va-dia-li-5/index.jsp",
    "https://vietjack.com/giao-duc-quoc-phong-10/index.jsp",
    "https://vietjack.com/giao-duc-quoc-phong-11/index.jsp",
    "https://vietjack.com/giao-duc-quoc-phong-12/index.jsp",
)

FOLLOW_KEYWORDS = (
    "series",
    "lop-1",
    "lop-2",
    "lop-3",
    "lop-4",
    "lop-5",
    "lop-6",
    "lop-7",
    "lop-8",
    "lop-9",
    "lop-10",
    "lop-11",
    "lop-12",
    "toan",
    "tieng-viet",
    "ngu-van",
    "soan-van",
    "tieng-anh",
    "vat-li",
    "vat-ly",
    "hoa-hoc",
    "sinh-hoc",
    "lich-su",
    "dia-li",
    "dia-ly",
    "gdcd",
    "dao-duc",
    "ktpl",
    "kinh-te-phap-luat",
    "tin-hoc",
    "cong-nghe",
    "khoa-hoc",
    "tu-nhien-xa-hoi",
    "khoa-hoc-tu-nhien",
    "lich-su-va-dia-li",
    "hoat-dong-trai-nghiem",
    "hdtn",
    "giao-duc-quoc-phong",
    "gdqp",
    "ly-thuyet",
    "tom-tat",
    "kien-thuc",
    "chuyen-de",
    "cac-dang",
    "phuong-phap",
    "soan",
    "giai-thich",
    "phan-tich",
    "noi-dung-chinh",
    "bo-cuc",
    "tac-gia",
    "tac-pham",
)

WRITE_KEYWORDS = (
    "ly-thuyet",
    "tom-tat",
    "kien-thuc",
    "chuyen-de",
    "cac-dang",
    "phuong-phap",
    "soan",
    "giai-thich",
    "phan-tich",
    "noi-dung-chinh",
    "bo-cuc",
    "tac-gia",
    "tac-pham",
)

PRIMARY_WRITE_KEYWORDS = (
    "ly-thuyet",
    "tom-tat",
    "kien-thuc",
    "chuyen-de",
    "cac-dang",
    "phuong-phap",
    "giai-thich",
)

EXCLUDE_KEYWORDS = (
    "de-thi",
    "de-kiem-tra",
    "trac-nghiem",
    "cau-hoi",
    "dap-an",
    "loi-giai",
    "van-mau",
    "tap-lam-van",
    "viet-doan-van",
    "viet-bai-van",
)

WRITE_BLOCKED_PATH_PATTERNS = (
    r"/index\.jsp$",
    r"^/series/",
    r"^/series/mon-[^/]+\.jsp$",
    r"/de-thi",
    r"/de-kiem-tra",
    r"/trac-nghiem",
)

BLOCKED_EXTENSIONS = (
    ".7z",
    ".apk",
    ".avi",
    ".css",
    ".csv",
    ".doc",
    ".docx",
    ".eot",
    ".gif",
    ".ico",
    ".jpeg",
    ".jpg",
    ".js",
    ".m4a",
    ".m4v",
    ".mov",
    ".mp3",
    ".mp4",
    ".pdf",
    ".png",
    ".ppt",
    ".pptx",
    ".rar",
    ".svg",
    ".ttf",
    ".webm",
    ".webp",
    ".woff",
    ".woff2",
    ".xls",
    ".xlsx",
    ".zip",
)

BLOCKED_PATH_PARTS = (
    "/ads/",
    "/ad/",
    "/app/",
    "/cdn-cgi/",
    "/dang-nhap",
    "/login",
    "/register",
    "/tai-app",
)

TRACKING_QUERY_PREFIXES = ("utm_",)
TRACKING_QUERY_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def normalize_text(value):
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(ch for ch in value if not unicodedata.combining(ch))
    value = value.lower()
    return re.sub(r"\s+", " ", value).strip()


def normalize_url(url):
    url, _fragment = urldefrag(url)
    parsed = urlparse(url.strip())
    scheme = (parsed.scheme or "https").lower()
    netloc = parsed.netloc.lower()
    if netloc == "www.vietjack.com":
        netloc = "vietjack.com"

    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")

    query_pairs = []
    for key, value in parse_qsl(parsed.query, keep_blank_values=True):
        key_lower = key.lower()
        if key_lower in TRACKING_QUERY_KEYS:
            continue
        if any(key_lower.startswith(prefix) for prefix in TRACKING_QUERY_PREFIXES):
            continue
        query_pairs.append((key, value))

    return urlunparse((scheme, netloc, path, "", urlencode(query_pairs), ""))


def is_vietjack_domain(url, include_subdomains=False):
    host = urlparse(url).netloc.lower()
    if host == "www.vietjack.com":
        host = "vietjack.com"
    if host == "vietjack.com":
        return True
    return include_subdomains and host.endswith(".vietjack.com")


def is_probably_html_url(url):
    path = urlparse(url).path.lower()
    if any(path.endswith(ext) for ext in BLOCKED_EXTENSIONS):
        return False
    return not any(part in path for part in BLOCKED_PATH_PARTS)


def keyword_matches(url, anchor_text="", keywords=FOLLOW_KEYWORDS):
    haystack = normalize_text(f"{url} {anchor_text}")
    return [keyword for keyword in keywords if keyword in haystack]


class VietjackLongTextAllSubjectsSpider(scrapy.Spider):
    name = "vietjack_long_text_all_subjects"
    allowed_domains = ["vietjack.com"]

    default_seed_urls = LONG_TEXT_SEED_URLS
    default_output = "data/raw/vietjack_long_text_all_subjects.jsonl.gz"
    default_min_text_chars = 1200
    include_keywords = FOLLOW_KEYWORDS
    write_keywords = WRITE_KEYWORDS
    exclude_keywords = EXCLUDE_KEYWORDS
    exclude_override_keywords = WRITE_KEYWORDS

    custom_settings = {
        "CLOSESPIDER_TIMEOUT": 0,
    }

    main_text_selectors = (
        "main ::text",
        "article ::text",
        "#main ::text",
        "#content ::text",
        ".content ::text",
        ".main-content ::text",
        ".entry-content ::text",
        "body ::text",
    )

    def __init__(
        self,
        seed_url=None,
        seed_urls=None,
        output=None,
        max_pages=None,
        min_text_chars=None,
        include_subdomains="false",
        require_keywords="true",
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.seed_urls = self._build_seed_urls(seed_url, seed_urls)
        self.seed_url = self.seed_urls[0]
        self.output = output or self.default_output
        self.max_pages = int(max_pages) if max_pages not in (None, "", "0") else None
        self.min_text_chars = (
            int(min_text_chars)
            if min_text_chars not in (None, "", "0")
            else self.default_min_text_chars
        )
        self.include_subdomains = str(include_subdomains).lower() in {"1", "true", "yes", "y"}
        self.require_keywords = str(require_keywords).lower() in {"1", "true", "yes", "y"}
        self.pages_written = 0
        self.seen_requests = set()

    def start_requests(self):
        for seed_url in self.seed_urls:
            yield self._request(seed_url, depth=0, priority=100, force=True)

    async def start(self):
        for seed_url in self.seed_urls:
            yield self._request(seed_url, depth=0, priority=100, force=True)

    def parse(self, response):
        canonical_url = normalize_url(response.url)
        content_type = response.headers.get("Content-Type", b"").decode("latin-1", errors="replace")

        if self._should_write_response(response, canonical_url, content_type):
            if self.max_pages and self.pages_written >= self.max_pages:
                raise CloseSpider(f"max_pages reached: {self.max_pages}")

            self.pages_written += 1
            yield RawHtmlItem(
                url=response.url,
                canonical_url=canonical_url,
                fetched_at=utc_now(),
                http_status=response.status,
                content_type=content_type,
                body_sha256=hashlib.sha256(response.body).hexdigest(),
                html=response.text,
            )
            self.logger.info(
                "[%s/%s] WRITE %s",
                self.pages_written,
                self.max_pages or "unlimited",
                canonical_url,
            )
            if self.max_pages and self.pages_written >= self.max_pages:
                raise CloseSpider(f"max_pages reached: {self.max_pages}")
        else:
            self.logger.debug("SKIP write %s", canonical_url)

        next_depth = int(response.meta.get("depth_custom", 0)) + 1
        for link in self._iter_candidate_links(response):
            request = self._request(
                link["url"],
                depth=next_depth,
                priority=link["priority"],
                force=False,
            )
            if request is not None:
                yield request

    def _request(self, url, depth, priority, force=False):
        canonical_url = normalize_url(url)
        if canonical_url in self.seen_requests:
            return None
        if not is_vietjack_domain(canonical_url, self.include_subdomains):
            return None
        if not is_probably_html_url(canonical_url):
            return None
        if self.require_keywords and not force and not self._profile_matches(canonical_url):
            return None

        self.seen_requests.add(canonical_url)
        return scrapy.Request(
            canonical_url,
            callback=self.parse,
            meta={"depth_custom": depth},
            priority=priority,
            dont_filter=False,
        )

    def _iter_candidate_links(self, response):
        for node in response.css("a[href]"):
            href = node.attrib.get("href")
            if not href:
                continue
            absolute_url = normalize_url(urljoin(response.url, href))
            if not is_vietjack_domain(absolute_url, self.include_subdomains):
                continue
            if not is_probably_html_url(absolute_url):
                continue

            anchor_text = " ".join(node.css("::text").getall())
            matches = self._profile_matches(absolute_url, anchor_text)
            if self.require_keywords and not matches:
                continue

            yield {
                "url": absolute_url,
                "priority": 10 + self._profile_score(matches),
            }

    def _should_write_response(self, response, canonical_url, content_type):
        if response.status != 200:
            return False
        if not any(kind in content_type.lower() for kind in HTML_CONTENT_TYPES):
            return False
        if not is_vietjack_domain(canonical_url, self.include_subdomains):
            return False
        if not is_probably_html_url(canonical_url):
            return False
        if self._is_write_blocked_url(canonical_url):
            return False
        if self.require_keywords and not self._profile_matches(canonical_url, keywords=self.write_keywords):
            return False
        return self._has_enough_meaningful_text(response)

    def _profile_matches(self, url, anchor_text="", keywords=None):
        include_matches = keyword_matches(url, anchor_text, keywords or self.include_keywords)
        if not include_matches:
            return []

        exclude_matches = keyword_matches(url, anchor_text, self.exclude_keywords)
        override_matches = keyword_matches(url, anchor_text, self.exclude_override_keywords)
        if exclude_matches and not override_matches:
            return []

        return include_matches

    def _profile_score(self, matches):
        primary_matches = [keyword for keyword in matches if keyword in PRIMARY_WRITE_KEYWORDS]
        strong_matches = [keyword for keyword in matches if keyword in self.write_keywords]
        return (80 * len(primary_matches)) + (10 * len(strong_matches)) + len(matches)

    def _is_write_blocked_url(self, url):
        path = urlparse(url).path.lower()
        return any(re.search(pattern, path) for pattern in WRITE_BLOCKED_PATH_PATTERNS)

    def _has_enough_meaningful_text(self, response):
        text = self._extract_main_text(response)
        text_length = len(text)
        long_paragraphs = self._count_long_paragraphs(response)
        link_text_length = len(self._normalize_visible_text(response.css("a ::text").getall()))

        if text_length < self.min_text_chars and long_paragraphs < 4:
            return False
        if text_length and link_text_length / text_length > 0.45:
            return False
        return True

    def _extract_main_text(self, response):
        best_text = ""
        for selector in self.main_text_selectors:
            text = self._normalize_visible_text(response.css(selector).getall())
            if len(text) > len(best_text):
                best_text = text
            if len(best_text) >= self.min_text_chars:
                break
        return best_text

    def _count_long_paragraphs(self, response):
        paragraphs = response.css("article p::text, main p::text, #content p::text, .content p::text, body p::text").getall()
        normalized = [self._normalize_visible_text([paragraph]) for paragraph in paragraphs]
        return sum(1 for paragraph in normalized if len(paragraph) >= 180)

    def _normalize_visible_text(self, values):
        text = " ".join(value.strip() for value in values if value and value.strip())
        return re.sub(r"\s+", " ", text).strip()

    def _build_seed_urls(self, seed_url, seed_urls):
        if seed_urls:
            raw_seed_urls = re.split(r"[\s,]+", seed_urls)
        elif seed_url:
            raw_seed_urls = (seed_url,)
        else:
            raw_seed_urls = self.default_seed_urls

        normalized_seed_urls = []
        for url in raw_seed_urls:
            if not url:
                continue
            canonical_url = normalize_url(url)
            if canonical_url not in normalized_seed_urls:
                normalized_seed_urls.append(canonical_url)

        return normalized_seed_urls or [normalize_url(DEFAULT_SEED_URL)]
