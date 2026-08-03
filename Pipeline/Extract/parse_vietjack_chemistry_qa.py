import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from Pipeline.Extract.vietjack_qa_common import parse_file


def main():
    parser = argparse.ArgumentParser(description="Parse VietJack chemistry QA raw HTML into question JSONL.")
    parser.add_argument("input", help="Input raw JSONL or JSONL gzip file")
    parser.add_argument("output", help="Output parsed QA JSONL or JSONL gzip file")
    parser.add_argument("--min-questions-per-page", type=int, default=1)
    args = parser.parse_args()

    pages, questions = parse_file(
        args.input,
        args.output,
        subject="hoa_hoc",
        min_questions_per_page=args.min_questions_per_page,
    )
    print(f"OK: parsed {questions} questions from {pages} pages")


if __name__ == "__main__":
    main()
