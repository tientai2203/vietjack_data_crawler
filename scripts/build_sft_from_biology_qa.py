import argparse
import gzip
import json
from pathlib import Path


def open_text(path, mode="rt"):
    return gzip.open(path, mode, encoding="utf-8") if str(path).endswith(".gz") else open(path, mode, encoding="utf-8")


def format_user_prompt(record):
    grade = record.get("grade")
    grade_text = f" lớp {grade}" if grade else ""
    choices = record.get("choices") or {}
    choice_lines = [f"{key}. {choices[key]}" for key in ("A", "B", "C", "D") if key in choices]
    return "\n".join(
        [
            f"Câu hỏi Sinh học{grade_text}: {record['question']}",
            *choice_lines,
        ]
    ).strip()


def format_assistant_answer(record, include_explanation=True, include_unanswered=False):
    answer = record.get("answer")
    explanation = record.get("explanation") or ""
    if not answer:
        if not include_unanswered:
            return None
        content = "Đáp án: "
        if include_explanation:
            content = f"{content}\nGiải thích: {explanation}"
        return content

    content = f"Đáp án: {answer}."
    if include_explanation and explanation:
        content = f"{content}\nGiải thích: {explanation}"
    return content


def to_sft_record(record, include_explanation=True, include_unanswered=False):
    assistant_answer = format_assistant_answer(
        record,
        include_explanation=include_explanation,
        include_unanswered=include_unanswered,
    )
    if not assistant_answer:
        return None

    return {
        "messages": [
            {
                "role": "system",
                "content": "Bạn là trợ lý học tập môn Sinh học. Hãy trả lời chính xác và giải thích ngắn gọn.",
            },
            {
                "role": "user",
                "content": format_user_prompt(record),
            },
            {
                "role": "assistant",
                "content": assistant_answer,
            },
        ],
        "metadata": {
            "source_url": record.get("source_url"),
            "subject": record.get("subject", "sinh_hoc"),
            "grade": record.get("grade"),
            "type": "multiple_choice",
            "exam_type": record.get("exam_type"),
            "book_series": record.get("book_series"),
            "section_no": record.get("section_no"),
            "question_no": record.get("question_no"),
            "page_title": record.get("page_title"),
            "answer": record.get("answer"),
            "explanation": record.get("explanation"),
            "has_answer": bool(record.get("answer")),
            "has_explanation": bool(record.get("explanation")),
        },
    }


def main():
    parser = argparse.ArgumentParser(description="Build SFT JSONL from parsed VietJack biology QA JSONL.")
    parser.add_argument("input", help="Input parsed QA JSONL or JSONL gzip file")
    parser.add_argument("output", help="Output SFT JSONL or JSONL gzip file")
    parser.add_argument("--no-explanation", action="store_true", help="Only train answer letter, without explanation text")
    parser.add_argument(
        "--include-unanswered",
        action="store_true",
        help="Keep records even when answer is missing; answer/explanation stay blank/null for audit datasets",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    total = 0
    written = 0
    with open_text(input_path) as source, open_text(output_path, "wt") as output:
        for line in source:
            if not line.strip():
                continue
            total += 1
            record = json.loads(line)
            sft_record = to_sft_record(
                record,
                include_explanation=not args.no_explanation,
                include_unanswered=args.include_unanswered,
            )
            if not sft_record:
                continue
            output.write(json.dumps(sft_record, ensure_ascii=False, sort_keys=True))
            output.write("\n")
            written += 1

    print(f"OK: wrote {written} SFT records from {total} parsed QA records")


if __name__ == "__main__":
    main()
