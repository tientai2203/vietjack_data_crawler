# VietJack Raw HTML Crawler

Scrapy project for crawling public raw HTML pages from `https://vietjack.com/`. The crawler is scoped to `vietjack.com`, obeys robots.txt, skips media/static/login URLs, and writes gzip JSONL files that can resume without duplicate `canonical_url` records.

## 1. Setup after clone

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

Expected spiders:

```text
vietjack_long_text
vietjack_qa
vietjack_raw
```

## 2. Crawl data

Run a small test first:

```bash
.venv/bin/scrapy crawl vietjack_long_text -a max_pages=20
.venv/bin/scrapy crawl vietjack_qa -a max_pages=20
```

Run larger crawls:

```bash
.venv/bin/scrapy crawl vietjack_long_text -a max_pages=50000
.venv/bin/scrapy crawl vietjack_qa -a max_pages=50000
```

Run without `max_pages` to crawl until the spider has no more matching URLs:

```bash
.venv/bin/scrapy crawl vietjack_long_text
.venv/bin/scrapy crawl vietjack_qa
```

Default outputs:

- `vietjack_long_text`: `data/raw/vietjack_long_text.jsonl.gz`
- `vietjack_qa`: `data/raw/vietjack_qa.jsonl.gz`
- `vietjack_raw`: `data/raw/vietjack_raw.jsonl.gz`

## 3. Spider purposes

- `vietjack_long_text`: pages such as `van-mau`, `tap-lam-van`, `viet-doan-van`, `viet-bai-van`, `nghi-luan`, `phan-tich`, `cam-nhan`.
- `vietjack_qa`: pages such as `toan`, `bai-tap`, `de-thi`, `trac-nghiem`, `cau-hoi`, `loi-giai`, `dap-an`, plus selected Tiếng Việt/Ngữ văn practice pages.
- `vietjack_raw`: legacy mixed crawler that keeps the original broad keyword behavior.

Useful arguments:

```bash
.venv/bin/scrapy crawl vietjack_qa \
  -a max_pages=1000 \
  -a seed_url=https://vietjack.com/series/index.jsp \
  -a output=data/raw/vietjack_qa.jsonl.gz \
  -a include_subdomains=false \
  -a require_keywords=true
```

## 4. Run on a server

Create logs directory:

```bash
mkdir -p logs
```

Run in background:

```bash
nohup .venv/bin/scrapy crawl vietjack_long_text \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_long_text.jsonl.gz \
  > logs/vietjack_long_text.log 2>&1 &

nohup .venv/bin/scrapy crawl vietjack_qa \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_qa.jsonl.gz \
  > logs/vietjack_qa.log 2>&1 &
```

Follow logs:

```bash
tail -f logs/vietjack_long_text.log
tail -f logs/vietjack_qa.log
```

Resume is automatic: run the same command with the same output file, and existing `canonical_url` values are skipped.

## 5. Validate and inspect output

Validate schema/domain/dedup:

```bash
.venv/bin/python scripts/validate_raw_jsonl.py data/raw/vietjack_long_text.jsonl.gz
.venv/bin/python scripts/validate_raw_jsonl.py data/raw/vietjack_qa.jsonl.gz
```

Count records:

```bash
gzip -cd data/raw/vietjack_long_text.jsonl.gz | wc -l
gzip -cd data/raw/vietjack_qa.jsonl.gz | wc -l
```

Preview records with `jq`:

```bash
gzip -cd data/raw/vietjack_qa.jsonl.gz \
  | head -n 3 \
  | jq '{url, canonical_url, fetched_at, http_status, content_type, html_length: (.html | length)}'
```

## 6. Raw schema

Each JSONL record contains:

- `url`
- `canonical_url`
- `fetched_at`
- `http_status`
- `content_type`
- `body_sha256`
- `html`

The project stores raw HTML only. It does not parse questions, answers, or long paragraphs yet.
