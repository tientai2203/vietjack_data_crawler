import argparse
import gzip
import json
import re
from pathlib import Path
from urllib.parse import urlparse

from parsel import Selector


CHOICE_RE = re.compile(
    r"(?<!\S)([A-D])[\.\)]\s*(.+?)(?=(?<!\S)[A-D][\.\)]\s*|\n\s*(?:Đáp án|Dap an|Lời giải|Loi giai|Hướng dẫn giải|Huong dan giai|Hiển thị đáp án|Câu\s+\d+\s*[:.])|$)",
    flags=re.IGNORECASE | re.DOTALL,
)
QUESTION_SPLIT_RE = re.compile(r"(?=\bCâu\s+\d+\s*[:.])", flags=re.IGNORECASE)
EXAM_SECTION_RE = re.compile(
    r"(?=(?:^|\n|\()\s*Đề(?:\s+thi)?(?:\s+số)?\s+\d+\b|(?:^|\n)\s*Đề\s+\d+\s*[:.])",
    flags=re.IGNORECASE,
)
EXAM_SECTION_NO_RE = re.compile(
    r"(?:^|\n|\()\s*Đề(?:\s+thi)?(?:\s+số)?\s+(\d+)\b|(?:^|\n)\s*Đề\s+(\d+)\s*[:.]",
    flags=re.IGNORECASE,
)
ANSWER_KEY_MARKER_RE = re.compile(
    r"(?m)^\s*(?:BẢNG ĐÁP ÁN|ĐÁP ÁN(?:\s+VÀ\s+(?:HƯỚNG\s+DẪN\s+GI[ẢÁA]I|THANG\s+ĐIỂM))?|ĐÁP ÁN\s+ĐỀ\s+THI.*|HƯỚNG DẪN TRẢ LỜI(?: VÀ ĐÁP Á[NP])?)\s*$",
    flags=re.IGNORECASE,
)


def open_text(path, mode="rt"):
    return gzip.open(path, mode, encoding="utf-8") if str(path).endswith(".gz") else open(path, mode, encoding="utf-8")


def normalize_space(value):
    return re.sub(r"[ \t\xa0]+", " ", value or "").strip()


def normalize_lines(value):
    lines = []
    for line in re.split(r"[\r\n]+", value or ""):
        line = normalize_space(line)
        if line:
            lines.append(line)
    return "\n".join(lines)


def normalize_for_dedup(value):
    return re.sub(r"\s+", " ", value or "").strip()


def visible_text(html):
    selector = Selector(text=html)
    for css in ("script", "style", "noscript", "svg", "iframe", "header", "footer", "nav"):
        for node in selector.css(css):
            node.root.drop_tree()

    candidates = []
    for css in (
        "main ::text",
        "article ::text",
        "#main ::text",
        "#content ::text",
        ".content ::text",
        ".main-content ::text",
        ".entry-content ::text",
        "body ::text",
    ):
        text = normalize_lines("\n".join(selector.css(css).getall()))
        if text:
            candidates.append(text)

    return max(candidates, key=len) if candidates else ""


def page_title(html):
    selector = Selector(text=html)
    title = selector.css("h1::text").get() or selector.css("title::text").get() or ""
    return normalize_space(title)


def infer_grade(url, title, text):
    haystack = f"{url} {title} {text[:500]}".lower()
    patterns = (
        r"lop-(\d{1,2})",
        r"lớp\s+(\d{1,2})",
        r"dia-li-(\d{1,2})",
        r"dia-ly-(\d{1,2})",
        r"lich-su-(\d{1,2})",
        r"sinh-hoc-(\d{1,2})",
        r"sinh-(\d{1,2})",
        r"vat-li-(\d{1,2})",
        r"vat-ly-(\d{1,2})",
        r"hoa-hoc-(\d{1,2})",
        r"hoa-(\d{1,2})",
    )
    for pattern in patterns:
        match = re.search(pattern, haystack)
        if match:
            grade = int(match.group(1))
            if 1 <= grade <= 12:
                return grade
    return None


def infer_exam_type(url, title):
    haystack = f"{url} {title}".lower()
    if "trac-nghiem" in haystack or "trắc nghiệm" in haystack:
        return "trac_nghiem"
    if "de-kiem-tra" in haystack or "đề kiểm tra" in haystack:
        return "de_kiem_tra"
    if "de-thi" in haystack or "đề thi" in haystack:
        return "de_thi"
    if "thpt-quoc-gia" in haystack or "tốt nghiệp" in haystack:
        return "on_thi_thpt"
    return "qa"


def infer_book_series(url, title):
    haystack = f"{url} {title}".lower()
    if "-kn" in haystack or "ket-noi" in haystack or "kết nối" in haystack:
        return "ket_noi_tri_thuc"
    if "-ct" in haystack or "chan-troi" in haystack or "chân trời" in haystack:
        return "chan_troi_sang_tao"
    if "-cd" in haystack or "canh-dieu" in haystack or "cánh diều" in haystack:
        return "canh_dieu"
    return None


def clean_boilerplate(text):
    remove_patterns = (
        r"(?m)^\s*Quảng cáo\s*$",
        r"Xem thêm.*",
        r"Tailieumoi.*",
        r"Khoá học.*",
        r"Đã có app VietJack.*",
        r"Theo dõi chúng tôi.*",
    )
    for pattern in remove_patterns:
        text = re.sub(pattern, "", text, flags=re.IGNORECASE | re.DOTALL)
    return text.strip()


def clean_field(text):
    text = normalize_space(text)
    text = text.replace("\ufeff", "")
    text = re.sub(r"\bQuảng cáo\b", "", text, flags=re.IGNORECASE)
    return normalize_space(text)


def extract_answer(block):
    patterns = (
        r"Đáp án đúng[ \t\xa0]*(?:là)?[ \t\xa0]*:?[ \t\r\n\xa0]*([A-D])\b",
        r"Đáp án[ \t\xa0]+cần[ \t\xa0]+chọn[ \t\xa0]+là[ \t\xa0]*:?[ \t\xa0]*([A-D])\b",
        r"Đáp án[ \t\xa0]*:?[ \t\r\n\xa0]*([A-D])\b(?=[ \t\r\n\xa0]*(?:Giải thích|Lời giải|Loi giai|$))",
        r"Đáp án[ \t\xa0]*:?[ \t\xa0]*([A-D])\b(?![ \t\xa0]*,)",
        r"Dap an[ \t\xa0]*:?[ \t\xa0]*([A-D])\b(?![ \t\xa0]*,)",
        r"Chọn[ \t\xa0]*:?[ \t\xa0]*([A-D])\b",
        r"Hiển thị đáp án[ \t\xa0]*([A-D])\b",
    )
    for pattern in patterns:
        match = re.search(pattern, block, flags=re.IGNORECASE)
        if match:
            return match.group(1).upper()
    return None


def extract_explanation(block):
    answer_explanation = re.search(
        r"Đáp án đúng[ \t\xa0]*(?:là)?[ \t\xa0]*:?[ \t\r\n\xa0]*[A-D]\b\s*(.+)$",
        block,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if answer_explanation:
        explanation = answer_explanation.group(1)
        explanation = re.sub(r"\bCâu\s+\d+\s*[:.].*$", "", explanation, flags=re.IGNORECASE | re.DOTALL)
        explanation = clean_field(explanation)
        return explanation or None

    match = re.search(r"(?:Lời giải|Loi giai|Hướng dẫn giải|Huong dan giai|Giải thích)\s*:?\s*(.+)$", block, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return None

    explanation = match.group(1)
    explanation = re.sub(r"^(?:Đáp án|Dap an)\s*:?\s*[A-D]\b[\.:\s-]*", "", explanation, flags=re.IGNORECASE)
    explanation = re.sub(
        r"Đáp án[ \t\xa0]+cần[ \t\xa0]+chọn[ \t\xa0]+là[ \t\xa0]*:?[ \t\xa0]*[A-D]\b.*$",
        "",
        explanation,
        flags=re.IGNORECASE | re.DOTALL,
    )
    explanation = re.sub(
        r"Chọn[ \t\xa0]*:?[ \t\xa0]*[A-D]\b\.?.*$",
        "",
        explanation,
        flags=re.IGNORECASE | re.DOTALL,
    )
    explanation = re.sub(
        r"Đáp án đúng[ \t\xa0]*(?:là)?[ \t\xa0]*:?[ \t\r\n\xa0]*[A-D]\b.*$",
        "",
        explanation,
        flags=re.IGNORECASE | re.DOTALL,
    )
    explanation = re.sub(r"\bCâu\s+\d+\s*[:.].*$", "", explanation, flags=re.IGNORECASE | re.DOTALL)
    explanation = clean_field(explanation)
    return explanation or None


def extract_page_answer_key(text):
    answer_key = {}
    match = ANSWER_KEY_MARKER_RE.search(text)
    if not match:
        return answer_key

    answer_text = text[match.end():]
    answer_text = re.split(
        r"\bPHẦN\s+(?:II\s*[:.]\s*)?TỰ\s*LUẬN\b|\bII\.\s*TỰ LUẬN\b|\bTỰ LUẬN\b",
        answer_text,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    for question_no, answer in re.findall(r"\b(\d{1,3})\s*[-.]\s*([A-D])\b", answer_text, flags=re.IGNORECASE):
        answer_key[int(question_no)] = answer.upper()
    answer_key.update(extract_vertical_answer_table(answer_text))
    return answer_key


def extract_vertical_answer_table(text):
    answer_key = {}
    matches = re.finditer(
        r"\bCâu\b\s+((?:\d{1,3}\s+)+)\bĐáp\s*án\b\s+((?:[A-D]\s+)+)",
        text,
    )
    for match in matches:
        question_numbers = [int(value) for value in re.findall(r"\d{1,3}", match.group(1))]
        answers = re.findall(r"[A-D]", match.group(2))
        if len(question_numbers) != len(answers):
            continue
        answer_key.update(dict(zip(question_numbers, answers)))

    lines = normalize_lines(text).splitlines()
    for index, line in enumerate(lines):
        if not re.fullmatch(r"Câu", line, flags=re.IGNORECASE):
            continue

        question_numbers = []
        cursor = index + 1
        while cursor < len(lines) and re.fullmatch(r"\d{1,3}", lines[cursor]):
            question_numbers.append(int(lines[cursor]))
            cursor += 1

        if (
            len(question_numbers) < 3
            or cursor >= len(lines)
            or not re.fullmatch(r"Đáp\s*án", lines[cursor], flags=re.IGNORECASE)
        ):
            continue

        cursor += 1
        answers = []
        while cursor < len(lines) and re.fullmatch(r"[A-D]", lines[cursor], flags=re.IGNORECASE):
            answers.append(lines[cursor].upper())
            cursor += 1

        if len(question_numbers) == len(answers):
            answer_key.update(dict(zip(question_numbers, answers)))

    for index, line in enumerate(lines):
        if not re.fullmatch(r"\d{1,3}", line):
            continue

        question_numbers = []
        cursor = index
        while cursor < len(lines) and re.fullmatch(r"\d{1,3}", lines[cursor]):
            question_numbers.append(int(lines[cursor]))
            cursor += 1

        if len(question_numbers) < 3:
            continue

        answers = []
        while cursor < len(lines) and re.fullmatch(r"[A-D]", lines[cursor], flags=re.IGNORECASE):
            answers.append(lines[cursor].upper())
            cursor += 1

        if len(question_numbers) == len(answers):
            answer_key.update(dict(zip(question_numbers, answers)))

    return answer_key


def extract_section_no(section, fallback):
    match = EXAM_SECTION_NO_RE.search(section)
    if not match:
        return fallback

    value = match.group(1) or match.group(2)
    try:
        return int(value)
    except (TypeError, ValueError):
        return fallback


def iter_exam_sections(text):
    sections = [section.strip() for section in EXAM_SECTION_RE.split(text) if section.strip()]
    if len(sections) <= 1:
        yield 1, text
        return

    fallback_section_no = 1
    for section in sections:
        if not EXAM_SECTION_NO_RE.search(section):
            continue
        section_no = extract_section_no(section, fallback_section_no)
        fallback_section_no += 1
        yield section_no, section


def main_exam_text(text):
    answer_marker = ANSWER_KEY_MARKER_RE.search(text)
    exam_marker = re.search(r"\bI\.\s*TRẮC NGHIỆM\b", text, flags=re.IGNORECASE)
    if not answer_marker or not exam_marker or exam_marker.start() >= answer_marker.start():
        return text
    return text[exam_marker.start():]


def parse_question_block(block, page_answer_key=None):
    block = clean_boilerplate(block)
    block = re.split(
        r"\n\s*(?:PHẦN\s+(?:II\s*[:.]\s*)?TỰ\s*LUẬN|II\.\s*TỰ LUẬN|BẢNG ĐÁP ÁN|ĐÁP ÁN VÀ HƯỚNG DẪN GIẢI|ĐÁP ÁN\s+ĐỀ\s+THI|HƯỚNG DẪN TRẢ LỜI)\b",
        block,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    question_match = re.match(r"\s*Câu\s+(\d+)\s*[:.]\s*(.+)", block, flags=re.IGNORECASE | re.DOTALL)
    if not question_match:
        return None

    question_no = int(question_match.group(1))
    body = question_match.group(2)
    first_choice = re.search(r"(?<!\S)A[\.\)]\s*", body)
    if not first_choice:
        return None

    question = clean_field(body[: first_choice.start()])
    choices = {}
    for match in CHOICE_RE.finditer(body):
        key = match.group(1).upper()
        value = clean_field(match.group(2))
        value = re.sub(r"\s*(?:Đáp án|Dap an|Lời giải|Loi giai|Hiển thị đáp án).*$", "", value, flags=re.IGNORECASE | re.DOTALL)
        if value:
            choices[key] = value

    if len(choices) < 4:
        return None

    answer = extract_answer(block)
    if not answer and page_answer_key:
        answer = page_answer_key.get(question_no)
    explanation = extract_explanation(block)
    if not answer and explanation:
        answer = extract_answer(explanation)

    return {
        "question_no": question_no,
        "question": question,
        "choices": {key: choices[key] for key in ("A", "B", "C", "D") if key in choices},
        "answer": answer,
        "explanation": explanation,
    }


def parse_answer_only_block(block):
    question_match = re.match(r"\s*Câu\s+(\d+)\s*[:.]\s*(.+)", block, flags=re.IGNORECASE | re.DOTALL)
    if not question_match:
        return None

    answer = extract_answer(block)
    if not answer:
        return None

    explanation = extract_explanation(block)
    return {
        "question_no": int(question_match.group(1)),
        "answer": answer,
        "explanation": explanation,
    }


def extract_answer_key_pairs(block):
    marker = re.search(
        r"BẢNG ĐÁP ÁN|Bảng đáp án|ĐÁP ÁN VÀ HƯỚNG DẪN GIẢI|Đáp án và hướng dẫn giải|ĐÁP ÁN VÀ THANG ĐIỂM|Đáp án và Thang điểm|ĐÁP ÁN\s+ĐỀ\s+THI.*|HƯỚNG DẪN TRẢ LỜI VÀ ĐÁP Á[NP]",
        block,
        flags=re.IGNORECASE,
    )
    if not marker:
        return []

    answer_text = block[marker.end():]
    answer_text = re.split(
        r"\bPHẦN\s+(?:II\s*[:.]\s*)?TỰ\s*LUẬN\b|\bII\.\s*TỰ LUẬN\b|\bTỰ LUẬN\b",
        answer_text,
        maxsplit=1,
        flags=re.IGNORECASE,
    )[0]
    pairs = [
        (int(question_no), answer.upper())
        for question_no, answer in re.findall(r"\b(\d{1,3})\s*[-.]\s*([A-D])\b", answer_text, flags=re.IGNORECASE)
    ]
    if pairs:
        merged = dict(pairs)
        merged.update(extract_vertical_answer_table(answer_text))
        return list(merged.items())

    return list(extract_vertical_answer_table(answer_text).items())


def assign_answer_to_nearest_pending(pending_without_answer, question_no, answer, explanation=""):
    for index in range(len(pending_without_answer) - 1, -1, -1):
        candidate = pending_without_answer[index]
        if candidate["question_no"] != question_no:
            continue
        candidate["answer"] = answer
        if explanation and not candidate.get("explanation"):
            candidate["explanation"] = explanation
        del pending_without_answer[index]
        return True
    return False


def iter_question_like_blocks(text):
    matches = list(QUESTION_SPLIT_RE.finditer(text))
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        block = text[start:end].strip()
        if block:
            yield block


def apply_page_answer_key(parsed, page_answer_key):
    if not page_answer_key:
        return

    question_no_counts = {}
    for question in parsed:
        question_no_counts[question["question_no"]] = question_no_counts.get(question["question_no"], 0) + 1

    for question in parsed:
        question_no = question["question_no"]
        if question["answer"] or question_no_counts.get(question_no) != 1:
            continue
        question["answer"] = page_answer_key.get(question_no)


def parse_record(record):
    url = record["canonical_url"]
    html = record["html"]
    title = page_title(html)
    text = visible_text(html)

    grade = infer_grade(url, title, text)
    exam_type = infer_exam_type(url, title)
    book_series = infer_book_series(url, title)

    parsed = []
    seen_questions = {}
    for section_index, (section_no, section_text) in enumerate(iter_exam_sections(text), start=1):
        section_answer_key = extract_page_answer_key(section_text)
        if section_answer_key:
            section_text = main_exam_text(section_text)

        section_parsed = []
        pending_without_answer = []
        for block in iter_question_like_blocks(section_text):
            question = parse_question_block(block, page_answer_key=section_answer_key)
            if not question:
                answer_key_pairs = extract_answer_key_pairs(block)
                if answer_key_pairs:
                    for question_no, answer in answer_key_pairs:
                        assign_answer_to_nearest_pending(pending_without_answer, question_no, answer)
                    continue

                answer_event = parse_answer_only_block(block)
                if answer_event:
                    assign_answer_to_nearest_pending(
                        pending_without_answer,
                        answer_event["question_no"],
                        answer_event["answer"],
                        answer_event["explanation"],
                    )
                continue

            dedup_key = (
                section_index,
                question["question_no"],
                normalize_for_dedup(question["question"])[:120],
            )
            if dedup_key in seen_questions:
                existing = seen_questions[dedup_key]
                if question.get("answer") and not existing.get("answer"):
                    existing["answer"] = question["answer"]
                    pending_without_answer[:] = [
                        pending
                        for pending in pending_without_answer
                        if pending is not existing
                    ]
                if question.get("explanation") and not existing.get("explanation"):
                    existing["explanation"] = question["explanation"]
                continue
            question.update(
                {
                    "source_url": url,
                    "page_title": title,
                    "subject": "dia_ly",
                    "grade": grade,
                    "exam_type": exam_type,
                    "book_series": book_series,
                    "section_no": section_no,
                }
            )
            question.setdefault("answer", None)
            question.setdefault("explanation", None)
            seen_questions[dedup_key] = question
            section_parsed.append(question)
            if not question["answer"]:
                pending_without_answer.append(question)

            answer_key_pairs = extract_answer_key_pairs(block)
            if answer_key_pairs:
                for question_no, answer in answer_key_pairs:
                    assign_answer_to_nearest_pending(pending_without_answer, question_no, answer)

        apply_page_answer_key(section_parsed, section_answer_key)
        parsed.extend(section_parsed)
    return parsed


def validate_source_record(record, line_number):
    required = {"canonical_url", "html"}
    missing = required - record.keys()
    if missing:
        raise ValueError(f"Line {line_number}: missing raw fields {sorted(missing)}")
    host = urlparse(record["canonical_url"]).netloc
    if host != "vietjack.com":
        raise ValueError(f"Line {line_number}: unexpected host {host}")


def parse_file(input_path, output_path, subject="dia_ly", min_questions_per_page=1):
    input_path = Path(input_path)
    output_path = Path(output_path)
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
            if len(page_questions) < min_questions_per_page:
                continue
            pages += 1
            for question in page_questions:
                question["subject"] = subject
                output.write(json.dumps(question, ensure_ascii=False, sort_keys=True))
                output.write("\n")
                questions += 1

    return pages, questions


def main():
    parser = argparse.ArgumentParser(description="Parse VietJack QA raw HTML into question JSONL.")
    parser.add_argument("input", help="Input raw JSONL or JSONL gzip file")
    parser.add_argument("output", help="Output parsed QA JSONL or JSONL gzip file")
    parser.add_argument("--min-questions-per-page", type=int, default=1)
    parser.add_argument("--subject", default="dia_ly", help="Subject value to write into parsed records")
    args = parser.parse_args()

    pages, questions = parse_file(
        args.input,
        args.output,
        subject=args.subject,
        min_questions_per_page=args.min_questions_per_page,
    )
    print(f"OK: parsed {questions} questions from {pages} pages")


if __name__ == "__main__":
    main()
