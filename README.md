# VietJack Long Text Raw HTML Crawler

Scrapy crawler for public long, meaningful HTML pages from `https://vietjack.com/`.

Main long-text spider:

```text
vietjack_all_subjects
```

It crawls across subjects and grades, follows VietJack subject hubs, and only writes pages that look like full explanation/theory/summary/analysis content. Hub pages, index pages, static files, login/app pages, exam pages, quiz pages, and short link-list pages are skipped from output.

Output is raw HTML only.

There are also dedicated raw candidate spiders for multiple-choice / exam QA:

```text
vietjack_geography_qa
vietjack_history_qa
vietjack_biology_qa
vietjack_physics_qa
vietjack_chemistry_qa
```

Use them when you want to build parsed QA or SFT datasets from subject-specific questions, quizzes, tests, and answer/explanation pages.

## Pipeline Layout

```text
Pipeline/
  Extract/
    vietjack_qa_common.py             # shared QA parser/extractor logic
    parse_vietjack_*_qa.py            # subject-specific parsed QA entrypoints
  Transform/
    vietjack_sft_common.py            # shared parsed QA -> SFT logic
    build_sft_from_*_qa.py            # parsed QA -> SFT JSONL
  Utils/
    validate_raw_jsonl.py             # raw JSONL/JSONL.GZ validator
    jsonl_gz_to_csv.py                # JSONL/JSONL.GZ preview converter
```

## 1. Setup

```bash
cd crawl_data
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check spider:

```bash
.venv/bin/scrapy list
```

Expected:

```text
vietjack_all_subjects
vietjack_geography_qa
vietjack_history_qa
vietjack_biology_qa
vietjack_physics_qa
vietjack_chemistry_qa
```

## 2. Run With Tmux And Log

Create folders:

```bash
mkdir -p logs data/raw
```

Start a tmux session:

```bash
tmux new -s vietjack_all_subjects
```

Run crawler inside tmux and write log:

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a min_text_chars=1200 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz \
  2>&1 | tee -a logs/vietjack_all_subjects.log
```

Run with a page limit:

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a max_pages=50000 \
  -a min_text_chars=1200 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz \
  2>&1 | tee -a logs/vietjack_all_subjects.log
```

Detach from tmux:

```text
Ctrl-b then d
```

Reattach:

```bash
tmux attach -t vietjack_all_subjects
```

Follow log from another shell:

```bash
tail -f logs/vietjack_all_subjects.log
```

Use the helper script:

```bash
bash run_crawler.sh
```

Or start a detached tmux session automatically:

```bash
./run_tmux_crawler.sh
```

With a page limit:

```bash
MAX_PAGES=50000 ./run_tmux_crawler.sh
```

## 3. Run Without Tmux

Smoke test:

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a max_pages=20 \
  -a min_text_chars=1200 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz
```

Background with `nohup`:

```bash
mkdir -p logs data/raw
nohup .venv/bin/scrapy crawl vietjack_all_subjects \
  -a max_pages=50000 \
  -a min_text_chars=1200 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz \
  > logs/vietjack_all_subjects.log 2>&1 &
```

## 4. Useful Arguments

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a max_pages=1000 \
  -a min_text_chars=1200 \
  -a seed_url=https://vietjack.com/series/index.jsp \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz \
  -a include_subdomains=false \
  -a require_keywords=true
```

Multiple seeds:

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a seed_urls=https://vietjack.com/series/index.jsp,https://vietjack.com/series/mon-vat-li.jsp \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz
```

Tune text length:

```bash
.venv/bin/scrapy crawl vietjack_all_subjects \
  -a min_text_chars=1800 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz
```

Lower `min_text_chars` finds more pages but may include thinner content. Higher values make output cleaner but slower to fill.

Resume is automatic when using the same output file.

## 5. Inspect Output

Validate:

```bash
.venv/bin/python Pipeline/Utils/validate_raw_jsonl.py data/raw/vietjack_all_subjects.jsonl.gz
```

Count records:

```bash
gzip -cd data/raw/vietjack_all_subjects.jsonl.gz | wc -l
```

Preview:

```bash
gzip -cd data/raw/vietjack_all_subjects.jsonl.gz \
  | head -n 3 \
  | jq '{url, canonical_url, fetched_at, http_status, content_type, html_length: (.html | length)}'
```

Convert a sample to CSV:

```bash
.venv/bin/python Pipeline/Utils/jsonl_gz_to_csv.py \
  data/raw/vietjack_all_subjects.jsonl.gz \
  data/raw/vietjack_all_subjects_sample.csv \
  -n 100
```

## 6. Raw Schema

Each JSONL record contains:

- `url`
- `canonical_url`
- `fetched_at`
- `http_status`
- `content_type`
- `body_sha256`
- `html`

## 7. Geography QA To SFT Pipeline

This pipeline has three stages:

1. Crawl raw candidate HTML pages.
2. Parse each page into question records.
3. Convert parsed questions to SFT `messages` JSONL.

### Crawl raw candidate pages

Smoke test:

```bash
.venv/bin/scrapy crawl vietjack_geography_qa \
  -a max_pages=20 \
  -a output=data/raw/vietjack_geography_qa.jsonl.gz
```

Larger run:

```bash
mkdir -p logs data/raw
.venv/bin/scrapy crawl vietjack_geography_qa \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_geography_qa.jsonl.gz \
  2>&1 | tee -a logs/vietjack_geography_qa.log
```

Optional seeds:

```bash
.venv/bin/scrapy crawl vietjack_geography_qa \
  -a seed_urls=https://vietjack.com/giai-dia-li-lop-9/index.jsp,https://vietjack.com/de-kiem-tra-lop-12/de-kiem-tra-dia-li-12.jsp \
  -a output=data/raw/vietjack_geography_qa.jsonl.gz
```

The spider writes only pages that look like Geography QA pages: URL has quiz/test signals and page text contains `Câu <số>`, A/B/C/D choices, and answer/explanation signals.

Validate raw output:

```bash
.venv/bin/python Pipeline/Utils/validate_raw_jsonl.py data/raw/vietjack_geography_qa.jsonl.gz
```

### Parse raw HTML to QA JSONL

```bash
mkdir -p data/parsed
.venv/bin/python Pipeline/Extract/parse_vietjack_geography_qa.py \
  data/raw/vietjack_geography_qa.jsonl.gz \
  data/parsed/vietjack_geography_qa.jsonl.gz
```

Parsed QA schema:

- `source_url`
- `page_title`
- `subject`
- `grade`
- `exam_type`
- `book_series`
- `section_no`
- `question_no`
- `question`
- `choices`
- `answer`
- `explanation`

If the parser cannot find an answer or explanation in the raw HTML, the field is still present and is written as `null`.

Preview:

```bash
gzip -cd data/parsed/vietjack_geography_qa.jsonl.gz \
  | head -n 3 \
  | jq '{source_url, grade, exam_type, section_no, question_no, question, choices, answer}'
```

### Build SFT JSONL

```bash
mkdir -p data/sft
.venv/bin/python Pipeline/Transform/build_sft_from_geography_qa.py \
  data/parsed/vietjack_geography_qa.jsonl.gz \
  data/sft/vietjack_geography_qa_sft.jsonl.gz
```

SFT schema:

```json
{
  "messages": [
    {"role": "system", "content": "..."},
    {"role": "user", "content": "Câu hỏi Địa lý lớp 10: ...\nA. ...\nB. ..."},
    {"role": "assistant", "content": "Đáp án: B.\nGiải thích: ..."}
  ],
  "metadata": {
    "source_url": "https://vietjack.com/...",
    "subject": "dia_ly",
    "grade": 10,
    "type": "multiple_choice",
    "exam_type": "trac_nghiem",
    "book_series": null,
    "section_no": 1,
    "question_no": 1,
    "page_title": "...",
    "answer": "B",
    "explanation": "...",
    "has_answer": true,
    "has_explanation": true
  }
}
```

If you only want the answer letter without explanation:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_geography_qa.py \
  data/parsed/vietjack_geography_qa.jsonl.gz \
  data/sft/vietjack_geography_qa_sft_no_explanation.jsonl.gz \
  --no-explanation
```

For audit/checking, keep questions even when `answer` is missing:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_geography_qa.py \
  data/parsed/vietjack_geography_qa.jsonl.gz \
  data/sft/vietjack_geography_qa_sft_audit.jsonl.gz \
  --include-unanswered
```

For training, prefer the default command because it skips questions without `answer`.

### Run the 5000-page Geography pipeline in tmux

```bash
SUBJECT=geography ./run_tmux_qa_pipeline.sh
```

Useful commands:

```bash
tmux attach -t vietjack_geography_qa_5000
```

```bash
tmux detach
```

Use `Ctrl-b` then `d` to detach from inside tmux.

```bash
tail -f "$(ls -t logs/vietjack_geography_qa_5000_pipeline_*.log | head -1)"
```

```bash
tmux kill-session -t vietjack_geography_qa_5000
```

Override the page limit or session name:

```bash
SUBJECT=geography MAX_PAGES=10000 SESSION_NAME=geo_10k ./run_tmux_qa_pipeline.sh
```

Stop early if the crawler scans too many pages without finding a new valid QA page:

```bash
SUBJECT=geography NO_WRITE_RESPONSE_LIMIT=1000 ./run_tmux_qa_pipeline.sh
```

## 8. History QA To SFT Pipeline

History uses the same raw and parsed schemas as Geography, but writes `subject: lich_su`
and uses History-specific seeds, filters, and SFT prompts.

Smoke crawl:

```bash
.venv/bin/scrapy crawl vietjack_history_qa \
  -a max_pages=20 \
  -a output=data/raw/vietjack_history_qa.jsonl.gz
```

Larger run:

```bash
mkdir -p logs data/raw
.venv/bin/scrapy crawl vietjack_history_qa \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_history_qa.jsonl.gz \
  2>&1 | tee -a logs/vietjack_history_qa.log
```

Parse raw HTML to QA JSONL:

```bash
mkdir -p data/parsed
.venv/bin/python Pipeline/Extract/parse_vietjack_history_qa.py \
  data/raw/vietjack_history_qa.jsonl.gz \
  data/parsed/vietjack_history_qa.jsonl.gz
```

Build SFT JSONL:

```bash
mkdir -p data/sft
.venv/bin/python Pipeline/Transform/build_sft_from_history_qa.py \
  data/parsed/vietjack_history_qa.jsonl.gz \
  data/sft/vietjack_history_qa_sft.jsonl.gz
```

For audit/checking, keep questions even when `answer` is missing:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_history_qa.py \
  data/parsed/vietjack_history_qa.jsonl.gz \
  data/sft/vietjack_history_qa_sft_audit.jsonl.gz \
  --include-unanswered
```

For training, prefer the default SFT command because it skips questions without
`answer`. Some elementary `Lịch sử và Địa lí` preview pages contain many
questions but no full answer key in the raw HTML.

### Run the 5000-page History pipeline in tmux

```bash
SUBJECT=history ./run_tmux_qa_pipeline.sh
```

Useful commands:

```bash
tmux attach -t vietjack_history_qa_5000
```

```bash
tail -f "$(ls -t logs/vietjack_history_qa_5000_pipeline_*.log | head -1)"
```

```bash
tmux kill-session -t vietjack_history_qa_5000
```

Override the page limit or session name:

```bash
SUBJECT=history MAX_PAGES=10000 SESSION_NAME=history_10k ./run_tmux_qa_pipeline.sh
```

Stop early if the crawler scans too many pages without finding a new valid QA page:

```bash
SUBJECT=history NO_WRITE_RESPONSE_LIMIT=1000 ./run_tmux_qa_pipeline.sh
```

## 9. Physics QA To SFT Pipeline

Physics uses the same raw and parsed schemas as Geography/History/Biology, but
writes `subject: vat_ly` and uses Physics-specific seeds for Vật Lí 10/11/12,
trắc nghiệm, đề kiểm tra, đề thi, and ôn thi THPT.

Smoke crawl:

```bash
.venv/bin/scrapy crawl vietjack_physics_qa \
  -a max_pages=20 \
  -a output=data/raw/vietjack_physics_qa.jsonl.gz
```

Run the full default 5000-page pipeline:

```bash
./run_physics_qa_5000_pipeline.sh
```

Parse raw HTML to QA JSONL:

```bash
mkdir -p data/parsed
.venv/bin/python Pipeline/Extract/parse_vietjack_physics_qa.py \
  data/raw/vietjack_physics_qa.jsonl.gz \
  data/parsed/vietjack_physics_qa.jsonl.gz
```

Build SFT JSONL:

```bash
mkdir -p data/sft
.venv/bin/python Pipeline/Transform/build_sft_from_physics_qa.py \
  data/parsed/vietjack_physics_qa.jsonl.gz \
  data/sft/vietjack_physics_qa_sft.jsonl.gz
```

For audit/checking, keep questions even when `answer` is missing:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_physics_qa.py \
  data/parsed/vietjack_physics_qa.jsonl.gz \
  data/sft/vietjack_physics_qa_sft_audit.jsonl.gz \
  --include-unanswered
```

Run the 5000-page Physics pipeline in tmux:

```bash
SUBJECT=physics ./run_tmux_qa_pipeline.sh
```

Override page limit:

```bash
SUBJECT=physics MAX_PAGES=10000 SESSION_NAME=physics_10k ./run_tmux_qa_pipeline.sh
```

## 10. Chemistry QA To SFT Pipeline

Chemistry uses the same raw and parsed schemas as Geography/History/Biology/Physics,
but writes `subject: hoa_hoc` and uses Chemistry-specific seeds for Hóa học 8/9/10/11/12,
trắc nghiệm, đề kiểm tra, đề thi, and ôn thi THPT.

Smoke crawl:

```bash
.venv/bin/scrapy crawl vietjack_chemistry_qa \
  -a max_pages=20 \
  -a output=data/raw/vietjack_chemistry_qa.jsonl.gz
```

Run the full default 5000-page pipeline:

```bash
./run_chemistry_qa_5000_pipeline.sh
```

Parse raw HTML to QA JSONL:

```bash
mkdir -p data/parsed
.venv/bin/python Pipeline/Extract/parse_vietjack_chemistry_qa.py \
  data/raw/vietjack_chemistry_qa.jsonl.gz \
  data/parsed/vietjack_chemistry_qa.jsonl.gz
```

Build SFT JSONL:

```bash
mkdir -p data/sft
.venv/bin/python Pipeline/Transform/build_sft_from_chemistry_qa.py \
  data/parsed/vietjack_chemistry_qa.jsonl.gz \
  data/sft/vietjack_chemistry_qa_sft.jsonl.gz
```

For audit/checking, keep questions even when `answer` is missing:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_chemistry_qa.py \
  data/parsed/vietjack_chemistry_qa.jsonl.gz \
  data/sft/vietjack_chemistry_qa_sft_audit.jsonl.gz \
  --include-unanswered
```

Run the 5000-page Chemistry pipeline in tmux:

```bash
SUBJECT=chemistry ./run_tmux_qa_pipeline.sh
```

Override page limit:

```bash
SUBJECT=chemistry MAX_PAGES=10000 SESSION_NAME=chemistry_10k ./run_tmux_qa_pipeline.sh
```

## 11. Biology QA To SFT Pipeline

Biology uses the same raw and parsed schemas as Geography/History, but writes
`subject: sinh_hoc` and uses Biology-specific seeds, filters, and SFT prompts.

Smoke crawl:

```bash
.venv/bin/scrapy crawl vietjack_biology_qa \
  -a max_pages=20 \
  -a output=data/raw/vietjack_biology_qa.jsonl.gz
```

Larger run:

```bash
mkdir -p logs data/raw
.venv/bin/scrapy crawl vietjack_biology_qa \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_biology_qa.jsonl.gz \
  2>&1 | tee -a logs/vietjack_biology_qa.log
```

Parse raw HTML to QA JSONL:

```bash
mkdir -p data/parsed
.venv/bin/python Pipeline/Extract/parse_vietjack_biology_qa.py \
  data/raw/vietjack_biology_qa.jsonl.gz \
  data/parsed/vietjack_biology_qa.jsonl.gz
```

Build SFT JSONL:

```bash
mkdir -p data/sft
.venv/bin/python Pipeline/Transform/build_sft_from_biology_qa.py \
  data/parsed/vietjack_biology_qa.jsonl.gz \
  data/sft/vietjack_biology_qa_sft.jsonl.gz
```

For audit/checking, keep questions even when `answer` is missing:

```bash
.venv/bin/python Pipeline/Transform/build_sft_from_biology_qa.py \
  data/parsed/vietjack_biology_qa.jsonl.gz \
  data/sft/vietjack_biology_qa_sft_audit.jsonl.gz \
  --include-unanswered
```

### Run the 5000-page Biology pipeline in tmux

```bash
SUBJECT=biology ./run_tmux_qa_pipeline.sh
```

Useful commands:

```bash
tmux attach -t vietjack_biology_qa_5000
```

```bash
tail -f "$(ls -t logs/vietjack_biology_qa_5000_pipeline_*.log | head -1)"
```

```bash
tmux kill-session -t vietjack_biology_qa_5000
```

Override the page limit or session name:

```bash
SUBJECT=biology MAX_PAGES=10000 SESSION_NAME=biology_10k ./run_tmux_qa_pipeline.sh
```

Stop early if the crawler scans too many pages without finding a new valid QA page:

```bash
SUBJECT=biology NO_WRITE_RESPONSE_LIMIT=1000 ./run_tmux_qa_pipeline.sh
```
