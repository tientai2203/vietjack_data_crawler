import re
from urllib.parse import urlparse

from vietjack_crawler.spiders.vietjack_all_subjects import keyword_matches
from vietjack_crawler.spiders.vietjack_geography_qa import (
    BLOCKED_WRITE_PATTERNS,
    WRITE_URL_KEYWORDS,
    VietjackGeographyQaSpider,
)


PHYSICS_QA_SEED_URLS = (
    "https://vietjack.com/series/mon-vat-li.jsp",
    "https://vietjack.com/giai-bai-tap-vat-li-10/index.jsp",
    "https://vietjack.com/giai-bai-tap-vat-li-11/index.jsp",
    "https://vietjack.com/giai-bai-tap-vat-ly-12/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-vat-li-10/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-vat-li-11/index.jsp",
    "https://vietjack.com/bai-tap-trac-nghiem-vat-li-12/index.jsp",
    "https://vietjack.com/de-kiem-tra-lop-10/de-kiem-tra-vat-li-10.jsp",
    "https://vietjack.com/de-kiem-tra-lop-11/de-kiem-tra-vat-li-11.jsp",
    "https://vietjack.com/de-kiem-tra-lop-12/de-kiem-tra-vat-li-12.jsp",
    "https://vietjack.com/on-thi-dai-hoc/index.jsp",
    "https://vietjack.com/luyen-thi-dai-hoc-mon-vat-li/index.jsp",
)

FOLLOW_KEYWORDS = (
    "series",
    "mon-vat-li",
    "vat-li",
    "vat-ly",
    "vat-li-",
    "vat-ly-",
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

SUBJECT_KEYWORDS = (
    "vat-li",
    "vat-ly",
    "vat li",
    "vat ly",
    "vật lí",
    "vật lý",
)


class VietjackPhysicsQaSpider(VietjackGeographyQaSpider):
    name = "vietjack_physics_qa"

    default_seed_urls = PHYSICS_QA_SEED_URLS
    default_output = "data/raw/vietjack_physics_qa.jsonl.gz"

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
