import argparse
import csv
import gzip
import json
from pathlib import Path


DEFAULT_FIELDS = (
    "url",
    "canonical_url",
    "fetched_at",
    "http_status",
    "content_type",
    "body_sha256",
    "html",
)


def open_text(path):
    path = str(path)
    return gzip.open(path, "rt", encoding="utf-8") if path.endswith(".gz") else open(path, "rt", encoding="utf-8")


def truncate(value, max_chars):
    if max_chars is None or value is None:
        return value
    value = str(value)
    if len(value) <= max_chars:
        return value
    return value[:max_chars] + "...[truncated]"


def parse_fields(fields):
    if not fields:
        return list(DEFAULT_FIELDS)
    return [field.strip() for field in fields.split(",") if field.strip()]


def convert(input_path, output_path, limit, fields, html_max_chars):
    input_path = Path(input_path)
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open_text(input_path) as src, output_path.open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()

        for line_number, line in enumerate(src, start=1):
            if limit is not None and count >= limit:
                break
            line = line.strip()
            if not line:
                continue

            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise SystemExit(f"Line {line_number}: invalid JSON: {exc}") from exc

            row = {field: record.get(field, "") for field in fields}
            if "html" in row:
                row["html"] = truncate(row["html"], html_max_chars)
            writer.writerow(row)
            count += 1

    return count


def main():
    parser = argparse.ArgumentParser(
        description="Convert the first N records from a JSONL/JSONL.GZ raw crawl file to CSV."
    )
    parser.add_argument("input", help="Input .jsonl or .jsonl.gz file")
    parser.add_argument("output", help="Output .csv file")
    parser.add_argument("-n", "--limit", type=int, default=10, help="Number of records to convert. Default: all")
    parser.add_argument(
        "--fields",
        default=",".join(DEFAULT_FIELDS),
        help="Comma-separated fields to export. Default: raw schema fields",
    )
    parser.add_argument(
        "--html-max-chars",
        type=int,
        default=5000,
        help="Truncate html column to this many characters. Use -1 to keep full html. Default: 5000",
    )

    args = parser.parse_args()
    html_max_chars = None if args.html_max_chars < 0 else args.html_max_chars
    fields = parse_fields(args.fields)

    count = convert(args.input, args.output, args.limit, fields, html_max_chars)
    print(f"OK: wrote {count} rows to {args.output}")


if __name__ == "__main__":
    main()
