# VietJack Long Text Raw HTML Crawler

Scrapy crawler for public long, meaningful HTML pages from `https://vietjack.com/`.

Only one spider is kept:

```text
vietjack_all_subjects
```

It crawls across subjects and grades, follows VietJack subject hubs, and only writes pages that look like full explanation/theory/summary/analysis content. Hub pages, index pages, static files, login/app pages, exam pages, quiz pages, and short link-list pages are skipped from output.

Output is raw HTML only.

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
.venv/bin/python scripts/validate_raw_jsonl.py data/raw/vietjack_all_subjects.jsonl.gz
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
.venv/bin/python scripts/jsonl_gz_to_csv.py \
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
