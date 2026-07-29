import hashlib
import re
from urllib.parse import urljoin, urlparse

import scrapy
from scrapy.exceptions import CloseSpider

from vietjack_crawler.items import RawHtmlItem
from vietjack_crawler.spiders.vietjack_all_subjects import (
    HTML_CONTENT_TYPES,
    is_probably_html_url,
    is_vietjack_domain,
    keyword_matches,
    normalize_url,
    utc_now,
)


GEOGRAPHY_QA_SEED_URLS = (
    "https://vietjack.com/series/mon-dia-li.jsp",
    "https://vietjack.com/giai-dia-li-lop-6/index.jsp",
    "https://vietjack.com/giai-dia-li-lop-7/index.jsp",
    "https://vietjack.com/giai-dia-li-lop-8/index.jsp",
    "https://vietjack.com/giai-dia-li-lop-9/index.jsp",
    "https://vietjack.com/giai-bai-tap-dia-li-10/index.jsp",
    "https://vietjack.com/giai-bai-tap-dia-li-11/index.jsp",
    "https://vietjack.com/giai-bai-tap-dia-li-12/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-dia-li-10/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-dia-li-11/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-dia-li-12/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-6/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-7/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-8/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-9/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-10/de-kiem-tra-dia-li-10.jsp",
    "https://vietjack.com/de-kiem-tra-lop-11/de-kiem-tra-dia-li-11.jsp",
    "https://vietjack.com/de-kiem-tra-lop-12/de-kiem-tra-dia-li-12.jsp",
    "https://vietjack.com/on-thi-dai-hoc/on-thi-thpt-quoc-gia-mon-dia-li.jsp",
)

FOLLOW_KEYWORDS = (
    "series",
    "mon-dia-li",
    "dia-li",
    "dia-ly",
    "lich-su-va-dia-li",
    "lop-6",
    "lop-7",
    "lop-8",
    "lop-9",
    "lop-10",
    "lop-11",
    "lop-12",
    "trac-nghiem",
    "bai-tap-trac-nghiem",
    "de-thi",
    "de-kiem-tra",
    "hoc-ki",
    "giua-ki",
    "tot-nghiep",
    "thpt-quoc-gia",
    "co-dap-an",
    "dap-an",
)

WRITE_URL_KEYWORDS = (
    "trac-nghiem",
    "bai-tap-trac-nghiem",
    "de-thi",
    "de-kiem-tra",
    "hoc-ki",
    "giua-ki",
    "tot-nghiep",
    "thpt-quoc-gia",
)

SUBJECT_KEYWORDS = (
    "dia-li",
    "dia-ly",
    "dia li",
    "dia ly",
    "địa lí",
    "địa lý",
    "lich-su-va-dia-li",
)

BLOCKED_WRITE_PATTERNS = (
    r"/index\.jsp$",
    r"^/series/",
    r"/bo-de-thi",
    r"/ly-thuyet",
    r"/tom-tat",
    r"/soan-",
    r"/van-mau",
)


class VietjackGeographyQaSpider(scrapy.Spider):
    name = "vietjack_geography_qa"
    allowed_domains = ["vietjack.com"]

    default_seed_urls = GEOGRAPHY_QA_SEED_URLS
    default_output = "data/raw/vietjack_geography_qa.jsonl.gz"

    custom_settings = {
        "CLOSESPIDER_TIMEOUT": 0,
    }

    def __init__(
        self,
        seed_url=None,
        seed_urls=None,
        output=None,
        max_pages=None,
        no_write_response_limit=1000,
        include_subdomains="false",
        require_keywords="true",
        min_questions=3,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.seed_urls = self._build_seed_urls(seed_url, seed_urls)
        self.output = output or self.default_output
        self.max_pages = int(max_pages) if max_pages not in (None, "", "0") else None
        self.no_write_response_limit = (
            int(no_write_response_limit)
            if no_write_response_limit not in (None, "", "0")
            else None
        )
        self.include_subdomains = str(include_subdomains).lower() in {"1", "true", "yes", "y"}
        self.require_keywords = str(require_keywords).lower() in {"1", "true", "yes", "y"}
        self.min_questions = int(min_questions)
        self.pages_written = 0
        self.responses_since_write = 0
        self.seen_requests = set()

    def start_requests(self):
        for seed_url in self.seed_urls:
            yield self._request(seed_url, priority=100 + self._score([], seed_url, ""), force=True)

    async def start(self):
        for seed_url in self.seed_urls:
            yield self._request(seed_url, priority=100 + self._score([], seed_url, ""), force=True)

    def parse(self, response):
        canonical_url = normalize_url(response.url)
        content_type = response.headers.get("Content-Type", b"").decode("latin-1", errors="replace")

        if self._should_write_response(response, canonical_url, content_type):
            if self.max_pages and self.pages_written >= self.max_pages:
                raise CloseSpider(f"max_pages reached: {self.max_pages}")

            self.pages_written += 1
            self.responses_since_write = 0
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
            self.responses_since_write += 1
            self.logger.debug("SKIP write %s", canonical_url)
            if (
                self.no_write_response_limit
                and self.responses_since_write >= self.no_write_response_limit
            ):
                raise CloseSpider(
                    "no write after "
                    f"{self.responses_since_write} responses "
                    f"(limit: {self.no_write_response_limit})"
                )

        for link in self._iter_candidate_links(response):
            request = self._request(link["url"], priority=link["priority"], force=False)
            if request is not None:
                yield request

    def _request(self, url, priority, force=False):
        canonical_url = normalize_url(url)
        if canonical_url in self.seen_requests:
            return None
        if not is_vietjack_domain(canonical_url, self.include_subdomains):
            return None
        if not is_probably_html_url(canonical_url):
            return None
        if self.require_keywords and not force and not self._matches_profile(canonical_url):
            return None

        self.seen_requests.add(canonical_url)
        return scrapy.Request(canonical_url, callback=self.parse, priority=priority, dont_filter=False)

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
            matches = self._matches_profile(absolute_url, anchor_text)
            if self.require_keywords and not matches:
                continue

            yield {
                "url": absolute_url,
                "priority": 10 + self._score(matches, absolute_url, anchor_text),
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
        if self._is_blocked_write_url(canonical_url):
            return False
        if self.require_keywords and not keyword_matches(canonical_url, keywords=WRITE_URL_KEYWORDS):
            return False

        text = self._visible_text(response)
        title = self._page_title(response)
        if self._looks_like_hub_page(canonical_url, title, text, response):
            return False
        if not self._has_geography_signal(canonical_url, text):
            return False
        return self._has_qa_signal(text)

    def _matches_profile(self, url, anchor_text=""):
        matches = keyword_matches(url, anchor_text, FOLLOW_KEYWORDS)
        if not matches:
            return []
        if not self._has_geography_signal(url, anchor_text):
            return []
        return matches

    def _score(self, matches, url, anchor_text):
        strong = keyword_matches(url, anchor_text, WRITE_URL_KEYWORDS)
        return (50 * len(strong)) + (10 * len(matches))

    def _is_blocked_write_url(self, url):
        path = urlparse(url).path.lower()
        return any(re.search(pattern, path) for pattern in BLOCKED_WRITE_PATTERNS)

    def _has_geography_signal(self, url, text):
        haystack = f"{url} {text}".lower()
        return any(keyword in haystack for keyword in SUBJECT_KEYWORDS)

    def _has_qa_signal(self, text):
        question_count = len(re.findall(r"\bCâu\s+\d+\s*[:.]", text, flags=re.IGNORECASE))
        choices_count = len(re.findall(r"(?:^|\s)[A-D][\.\)]\s+", text))
        valued_answer_count = len(
            re.findall(
                r"(?:Đáp án|Dap an)[ \t\xa0]*:?[ \t\xa0]*[A-D]\b(?![ \t\xa0]*,)|Chọn[ \t\xa0]*:?[ \t\xa0]*[A-D]\b|Đáp án[ \t\xa0]+cần[ \t\xa0]+chọn[ \t\xa0]+là[ \t\xa0]*:?[ \t\xa0]*[A-D]\b|Đáp án đúng[ \t\xa0]*(?:là)?[ \t\xa0]*:?[ \t\r\n\xa0]*[A-D]\b",
                text,
                flags=re.IGNORECASE,
            )
        )
        reveal_answer_count = len(re.findall(r"Hiển thị đáp án", text, flags=re.IGNORECASE))
        return (
            question_count >= self.min_questions
            and choices_count >= self.min_questions * 3
            and (valued_answer_count >= self.min_questions or reveal_answer_count >= self.min_questions)
        )

    def _looks_like_hub_page(self, url, title, text, response):
        path = urlparse(url).path.lower()
        title_lower = title.lower()
        if "/index.jsp" in path or "/bo-de-thi" in path:
            return True
        if title_lower.startswith(("100+", "200+", "500+", "bộ đề thi")):
            return True

        link_text = self._link_text(response)
        link_ratio = len(link_text) / max(len(text), 1)
        detail_link_count = len(re.findall(r"\bXem chi tiết\b", text, flags=re.IGNORECASE))
        return detail_link_count >= 5 and link_ratio > 0.25

    def _visible_text(self, response):
        selectors = (
            "main ::text",
            "article ::text",
            "#main ::text",
            "#content ::text",
            ".content ::text",
            ".main-content ::text",
            ".entry-content ::text",
            "body ::text",
        )
        best_text = ""
        for selector in selectors:
            text = " ".join(part.strip() for part in response.css(selector).getall() if part.strip())
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) > len(best_text):
                best_text = text
        return best_text

    def _link_text(self, response):
        text = " ".join(part.strip() for part in response.css("a ::text").getall() if part.strip())
        return re.sub(r"\s+", " ", text).strip()

    def _page_title(self, response):
        title = response.css("h1::text").get() or response.css("title::text").get() or ""
        return re.sub(r"\s+", " ", title).strip()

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
        return normalized_seed_urls
