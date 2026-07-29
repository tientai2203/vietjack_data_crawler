import gzip
import json
import logging
import shutil
from datetime import datetime, timezone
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
        output = getattr(spider, "output", "data/raw/vietjack_all_subjects.jsonl.gz")
        self.output_path = Path(output)
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self._repair_truncated_gzip_jsonl(self.output_path)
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

    @classmethod
    def _repair_truncated_gzip_jsonl(cls, path):
        if not path.exists() or path.suffix != ".gz":
            return

        try:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                for _line in handle:
                    pass
            return
        except EOFError:
            logger.warning("Detected truncated gzip output, repairing readable records: %s", path)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        backup_path = path.with_name(f"{path.name}.corrupt-{timestamp}")
        repaired_path = path.with_name(f"{path.name}.repairing-{timestamp}")

        shutil.move(path, backup_path)
        records_repaired = cls._copy_readable_jsonl_gzip_records(backup_path, repaired_path)
        repaired_path.replace(path)
        logger.warning(
            "Repaired %s readable records from %s; corrupt original kept at %s",
            records_repaired,
            path,
            backup_path,
        )

    @staticmethod
    def _copy_readable_jsonl_gzip_records(source_path, target_path):
        records = 0
        with gzip.open(target_path, "wt", encoding="utf-8") as output:
            try:
                with gzip.open(source_path, "rt", encoding="utf-8") as source:
                    for line in source:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        output.write(line)
                        output.write("\n")
                        records += 1
            except EOFError:
                pass
        return records
