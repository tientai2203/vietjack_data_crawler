# VietJack Long Text Raw HTML Crawler

Scrapy project for crawling public long, meaningful HTML pages from `https://vietjack.com/`.

The project keeps one spider only:

```text
vietjack_long_text_all_subjects
```

It crawls across subjects and grades, follows VietJack subject hubs, and only writes pages that look like full explanation/theory/summary/analysis content. Hub pages, index pages, static files, login/app pages, exam pages, quiz pages, and short link-list pages are skipped from output.

Output is raw HTML only. No text extraction fields are added to the saved records.

## 1. Setup After Clone

Requires Python 3.10+.

```bash
cd crawl_data
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check Scrapy can load the project:

```bash
.venv/bin/scrapy list
```

Expected output:

```text
vietjack_long_text_all_subjects
```

## 2. Run Crawl

Small smoke test:

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a max_pages=20 \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz
```

Larger crawl:

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz
```

Run without `max_pages` to crawl until no more matching URLs are found:

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz
```

Default output:

```text
data/raw/vietjack_long_text_all_subjects.jsonl.gz
```

Resume is automatic: run the same command with the same output file, and existing `canonical_url` values are skipped.

## 3. Useful Arguments

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a max_pages=1000 \
  -a min_text_chars=1200 \
  -a seed_url=https://vietjack.com/series/index.jsp \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  -a include_subdomains=false \
  -a require_keywords=true
```

Multiple custom seeds can be passed as comma-separated URLs:

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a seed_urls=https://vietjack.com/series/index.jsp,https://vietjack.com/series/mon-vat-li.jsp
```

Increase or decrease content strictness:

```bash
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a min_text_chars=1800
```

Lower `min_text_chars` finds more pages but may include thinner content. Higher values make output cleaner but slower to fill.

## 4. Run On Server

Create logs directory:

```bash
mkdir -p logs
```

Run in background with `nohup`:

```bash
nohup .venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  > logs/vietjack_long_text_all_subjects.log 2>&1 &
```

Follow logs:

```bash
tail -f logs/vietjack_long_text_all_subjects.log
```

Run with `tmux`:

```bash
tmux new -s vietjack_long_text_all_subjects
.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  > logs/vietjack_long_text_all_subjects.log 2>&1
```

Detach from tmux with `Ctrl-b` then `d`. Reattach:

```bash
tmux attach -t vietjack_long_text_all_subjects
```

## 5. Validate And Inspect Output

Validate schema/domain/dedup:

```bash
.venv/bin/python scripts/validate_raw_jsonl.py data/raw/vietjack_long_text_all_subjects.jsonl.gz
```

Count records:

```bash
gzip -cd data/raw/vietjack_long_text_all_subjects.jsonl.gz | wc -l
```

Preview records with `jq`:

```bash
gzip -cd data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  | head -n 3 \
  | jq '{url, canonical_url, fetched_at, http_status, content_type, html_length: (.html | length)}'
```

Convert a small sample to CSV:

```bash
.venv/bin/python scripts/jsonl_gz_to_csv.py \
  data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  data/raw/vietjack_long_text_all_subjects_sample.csv \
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
