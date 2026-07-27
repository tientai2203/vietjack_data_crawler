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

LEGACY_KEYWORDS = (
    "toan",
    "giai-toan",
    "bai-tap-toan",
    "de-thi-toan",
    "tieng-viet",
    "ngu-van",
    "soan-van",
    "van-mau",
    "tap-lam-van",
    "luyen-tu-va-cau",
    "tap-doc",
    "ke-chuyen",
    "viet-doan-van",
    "viet-bai-van",
)

LONG_TEXT_KEYWORDS = (
    "van-mau",
    "tap-lam-van",
    "viet-doan-van",
    "viet-bai-van",
    "viet-van-ban",
    "viet-mot-doan",
    "viet-mot-bai",
    "doan-van",
    "bai-van",
    "ke-lai",
    "phan-tich",
    "cam-nhan",
    "nghi-luan",
    "thuyet-minh",
)

LONG_TEXT_EXCLUDE_KEYWORDS = (
    "de-thi",
    "trac-nghiem",
    "bai-tap",
)

QA_KEYWORDS = (
    "toan",
    "giai-toan",
    "bai-tap-toan",
    "de-thi-toan",
    "trac-nghiem",
    "dap-an",
    "loi-giai",
    "cau-hoi",
    "bai-tap",
    "tieng-viet",
    "ngu-van",
    "soan-van",
)

QA_WRITE_KEYWORDS = (
    "toan",
    "giai-toan",
    "bai-tap-toan",
    "de-thi-toan",
    "de-thi",
    "trac-nghiem",
    "dap-an",
    "loi-giai",
    "cau-hoi",
    "bai-tap",
    "thuc-hanh-tieng-viet",
)

QA_EXCLUDE_KEYWORDS = (
    "van-mau",
    "tap-lam-van",
    "viet-doan-van",
    "viet-bai-van",
    "viet-mot-doan",
    "viet-mot-bai",
    "doan-van",
    "bai-van",
)

QA_EXCLUDE_OVERRIDE_KEYWORDS = (
    "toan",
    "giai-toan",
    "bai-tap-toan",
    "de-thi-toan",
    "trac-nghiem",
    "dap-an",
    "loi-giai",
    "cau-hoi",
    "bai-tap",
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


def keyword_matches(url, anchor_text="", keywords=LEGACY_KEYWORDS):
    haystack = normalize_text(f"{url} {anchor_text}")
    return [keyword for keyword in keywords if keyword in haystack]


class BaseVietjackRawSpider(scrapy.Spider):
    allowed_domains = ["vietjack.com"]
    default_output = "data/raw/vietjack_raw.jsonl.gz"
    include_keywords = LEGACY_KEYWORDS
    write_keywords = None
    exclude_keywords = ()
    exclude_override_keywords = ()
    write_seed_page = True

    custom_settings = {
        "CLOSESPIDER_TIMEOUT": 0,
    }

    def __init__(
        self,
        seed_url=DEFAULT_SEED_URL,
        output=None,
        max_pages=None,
        include_subdomains="false",
        require_keywords="true",
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.seed_url = normalize_url(seed_url)
        self.output = output or self.default_output
        self.max_pages = int(max_pages) if max_pages not in (None, "", "0") else None
        self.include_subdomains = str(include_subdomains).lower() in {"1", "true", "yes", "y"}
        self.require_keywords = str(require_keywords).lower() in {"1", "true", "yes", "y"}
        self.pages_written = 0
        self.seen_requests = set()

    def start_requests(self):
        yield self._request(self.seed_url, depth=0, priority=100, force=True)

    async def start(self):
        yield self._request(self.seed_url, depth=0, priority=100, force=True)

    def parse(self, response):
        canonical_url = normalize_url(response.url)
        content_type = response.headers.get("Content-Type", b"").decode("latin-1", errors="replace")

        should_write = self._should_write_response(response, canonical_url, content_type)
        if should_write:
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
        if not self.require_keywords:
            return True
        if self.write_seed_page and canonical_url == self.seed_url:
            return True
        return bool(self._profile_matches(canonical_url, keywords=self._write_keywords))

    @property
    def _write_keywords(self):
        return self.write_keywords or self.include_keywords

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
        return len(matches)


class VietjackRawSpider(BaseVietjackRawSpider):
    name = "vietjack_raw"
    default_output = "data/raw/vietjack_raw.jsonl.gz"
    include_keywords = LEGACY_KEYWORDS
    write_keywords = LEGACY_KEYWORDS
    write_seed_page = True


class VietjackLongTextSpider(BaseVietjackRawSpider):
    name = "vietjack_long_text"
    default_output = "data/raw/vietjack_long_text.jsonl.gz"
    include_keywords = LONG_TEXT_KEYWORDS
    write_keywords = LONG_TEXT_KEYWORDS
    exclude_keywords = LONG_TEXT_EXCLUDE_KEYWORDS
    exclude_override_keywords = LONG_TEXT_KEYWORDS
    write_seed_page = False

    def _profile_score(self, matches):
        return 5 * len(matches)


class VietjackQaSpider(BaseVietjackRawSpider):
    name = "vietjack_qa"
    default_output = "data/raw/vietjack_qa.jsonl.gz"
    include_keywords = QA_KEYWORDS
    write_keywords = QA_WRITE_KEYWORDS
    exclude_keywords = QA_EXCLUDE_KEYWORDS
    exclude_override_keywords = QA_EXCLUDE_OVERRIDE_KEYWORDS
    write_seed_page = False

    def _profile_score(self, matches):
        strong_matches = [keyword for keyword in matches if keyword in QA_WRITE_KEYWORDS]
        return (20 * len(strong_matches)) + len(matches)
