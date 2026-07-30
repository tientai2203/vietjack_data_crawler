import re
from urllib.parse import urlparse

from vietjack_crawler.spiders.vietjack_all_subjects import keyword_matches
from vietjack_crawler.spiders.vietjack_geography_qa import (
    BLOCKED_WRITE_PATTERNS,
    WRITE_URL_KEYWORDS,
    VietjackGeographyQaSpider,
)


CHEMISTRY_QA_SEED_URLS = (
    "https://vietjack.com/series/mon-hoa-hoc.jsp",
    "https://vietjack.com/hoa-hoc-lop-8/index.jsp",
    "https://vietjack.com/hoa-hoc-lop-9/index.jsp",
    "https://vietjack.com/hoa-hoc-10-kn/index.jsp",
    "https://vietjack.com/hoa-hoc-10-ct/index.jsp",
    "https://vietjack.com/hoa-hoc-10-cd/index.jsp",
    "https://vietjack.com/hoa-hoc-11-kn/index.jsp",
    "https://vietjack.com/hoa-hoc-11-ct/index.jsp",
    "https://vietjack.com/hoa-hoc-11-cd/index.jsp",
    "https://vietjack.com/hoa-hoc-12-kn/index.jsp",
    "https://vietjack.com/hoa-hoc-12-ct/index.jsp",
    "https://vietjack.com/hoa-hoc-12-cd/index.jsp",
    "https://vietjack.com/hoa-hoc-10-kn/trac-nghiem-hoa-hoc-lop-10-ket-noi.jsp",
    "https://vietjack.com/hoa-hoc-10-ct/trac-nghiem-hoa-hoc-lop-10-chan-troi.jsp",
    "https://vietjack.com/hoa-hoc-10-cd/trac-nghiem-hoa-hoc-lop-10-canh-dieu.jsp",
    "https://vietjack.com/hoa-hoc-11-kn/trac-nghiem-hoa-hoc-lop-11-ket-noi.jsp",
    "https://vietjack.com/hoa-hoc-11-ct/trac-nghiem-hoa-hoc-lop-11-chan-troi.jsp",
    "https://vietjack.com/hoa-hoc-11-cd/trac-nghiem-hoa-hoc-lop-11-canh-dieu.jsp",
    "https://vietjack.com/hoa-hoc-12-kn/trac-nghiem-hoa-hoc-lop-12-ket-noi.jsp",
    "https://vietjack.com/hoa-hoc-12-ct/trac-nghiem-hoa-hoc-lop-12-chan-troi.jsp",
    "https://vietjack.com/hoa-hoc-12-cd/trac-nghiem-hoa-hoc-lop-12-canh-dieu.jsp",
    "https://vietjack.com/de-kiem-tra-lop-8/de-kiem-tra-hoa-hoc-8.jsp",
    "https://vietjack.com/de-kiem-tra-lop-9/de-kiem-tra-hoa-hoc-9.jsp",
    "https://vietjack.com/de-kiem-tra-lop-10/de-kiem-tra-hoa-hoc-10.jsp",
    "https://vietjack.com/de-kiem-tra-lop-11/de-kiem-tra-hoa-hoc-11.jsp",
    "https://vietjack.com/de-kiem-tra-lop-12/de-kiem-tra-hoa-hoc-12.jsp",
    "https://vietjack.com/on-thi-dai-hoc/de-on-thi-thpt-quoc-gia-mon-hoa.jsp",
)

FOLLOW_KEYWORDS = (
    "series",
    "mon-hoa-hoc",
    "hoa-hoc",
    "hoa-hoc-lop",
    "hoa-",
    "mon-hoa",
    "hoa8",
    "hoa9",
    "hoa10",
    "hoa11",
    "hoa12",
    "khoa-hoc-tu-nhien",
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
    "hoa-hoc",
    "hoa hoc",
    "hóa học",
    "hoá học",
    "hoa-8",
    "hoa-9",
    "hoa-10",
    "hoa-11",
    "hoa-12",
    "hoa8",
    "hoa9",
    "hoa10",
    "hoa11",
    "hoa12",
    "khoa-hoc-tu-nhien",
)


class VietjackChemistryQaSpider(VietjackGeographyQaSpider):
    name = "vietjack_chemistry_qa"

    default_seed_urls = CHEMISTRY_QA_SEED_URLS
    default_output = "data/raw/vietjack_chemistry_qa.jsonl.gz"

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
