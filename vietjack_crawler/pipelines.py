import gzip
import json
import logging
from pathlib import Path

from itemadapter import ItemAdapter


logger = logging.getLogger(__name__)


class RawHtmlPipeline:
    required_fields = {
        "url",
        "canonical_url",
        "fetched_at",
        "http_status",
        "content_type",
        "body_sha256",
        "html",
    }

    @classmethod
    def from_crawler(cls, crawler):
        pipeline = cls()
        pipeline.crawler = crawler
        return pipeline

    def open_spider(self):
        spider = self.crawler.spider
        output = getattr(spider, "output", "data/raw/vietjack_long_text_all_subjects.jsonl.gz")
        self.output_path = Path(output)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.seen = self._load_existing_urls(self.output_path)
        self.file = gzip.open(self.output_path, "at", encoding="utf-8")

    def close_spider(self):
        self.file.close()

    def process_item(self, item):
        data = dict(ItemAdapter(item))
        missing = self.required_fields - data.keys()
        if missing:
            raise ValueError(f"Raw HTML item is missing fields: {sorted(missing)}")

        canonical_url = data["canonical_url"]
        if canonical_url in self.seen:
            logger.debug("Skipping duplicate raw record: %s", canonical_url)
            return item

        self.file.write(json.dumps(data, ensure_ascii=False, sort_keys=True))
        self.file.write("\n")
        self.file.flush()
        self.seen.add(canonical_url)
        return item

    @staticmethod
    def _load_existing_urls(path):
        seen = set()
        if not path.exists():
            return seen

        opener = gzip.open if path.suffix == ".gz" else open
        with opener(path, "rt", encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                canonical_url = record.get("canonical_url")
                if canonical_url:
                    seen.add(canonical_url)
        return seen
