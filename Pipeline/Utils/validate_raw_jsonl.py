import gzip
import json
import sys
from urllib.parse import urlparse


REQUIRED_FIELDS = {
    "url",
    "canonical_url",
    "fetched_at",
    "http_status",
    "content_type",
    "body_sha256",
    "html",
}


def open_text(path):
    return gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, "rt", encoding="utf-8")


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python Pipeline/Utils/validate_raw_jsonl.py <path.jsonl[.gz]>")

    path = sys.argv[1]
    count = 0
    seen = set()
    with open_text(path) as handle:
        for line_number, line in enumerate(handle, start=1):
            record = json.loads(line)
            missing = REQUIRED_FIELDS - record.keys()
            if missing:
                raise SystemExit(f"Line {line_number}: missing fields {sorted(missing)}")

            host = urlparse(record["canonical_url"]).netloc
            if host != "vietjack.com":
                raise SystemExit(f"Line {line_number}: unexpected host {host}")

            canonical_url = record["canonical_url"]
            if canonical_url in seen:
                raise SystemExit(f"Line {line_number}: duplicate canonical_url {canonical_url}")
            seen.add(canonical_url)
            count += 1

    print(f"OK: {count} raw records")


if __name__ == "__main__":
    main()
