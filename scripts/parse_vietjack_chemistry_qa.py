import argparse
import gzip
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.parse_vietjack_geography_qa import parse_record, validate_source_record


def open_text(path, mode="rt"):
    return gzip.open(path, mode, encoding="utf-8") if str(path).endswith(".gz") else open(path, mode, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Parse VietJack chemistry QA raw HTML into question JSONL.")
    parser.add_argument("input", help="Input raw JSONL or JSONL gzip file")
    parser.add_argument("output", help="Output parsed QA JSONL or JSONL gzip file")
    parser.add_argument("--min-questions-per-page", type=int, default=1)
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    pages = 0
    questions = 0
    with open_text(input_path) as source, open_text(output_path, "wt") as output:
        for line_number, line in enumerate(source, start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            validate_source_record(record, line_number)
            page_questions = parse_record(record)
            if len(page_questions) < args.min_questions_per_page:
                continue
            pages += 1
            for question in page_questions:
                question["subject"] = "hoa_hoc"
                output.write(json.dumps(question, ensure_ascii=False, sort_keys=True))
                output.write("\n")
                questions += 1

    print(f"OK: parsed {questions} questions from {pages} pages")


if __name__ == "__main__":
    main()
