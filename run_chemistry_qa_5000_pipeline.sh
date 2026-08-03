#!/usr/bin/env bash
set -euo pipefail

MAX_PAGES="${MAX_PAGES:-5000}"
NO_WRITE_RESPONSE_LIMIT="${NO_WRITE_RESPONSE_LIMIT:-1000}"
RAW_OUTPUT="${RAW_OUTPUT:-data/raw/vietjack_chemistry_qa_5000.jsonl.gz}"
PARSED_OUTPUT="${PARSED_OUTPUT:-data/parsed/vietjack_chemistry_qa_5000.jsonl}"
SFT_OUTPUT="${SFT_OUTPUT:-data/sft/vietjack_chemistry_qa_5000_sft.jsonl}"
SFT_AUDIT_OUTPUT="${SFT_AUDIT_OUTPUT:-data/sft/vietjack_chemistry_qa_5000_sft_audit.jsonl}"
LOG_FILE="${LOG_FILE:-logs/vietjack_chemistry_qa_5000_pipeline_$(date +%Y%m%d_%H%M%S).log}"

mkdir -p \
  "$(dirname "$RAW_OUTPUT")" \
  "$(dirname "$PARSED_OUTPUT")" \
  "$(dirname "$SFT_OUTPUT")" \
  "$(dirname "$SFT_AUDIT_OUTPUT")" \
  "$(dirname "$LOG_FILE")"

exec > >(tee -a "$LOG_FILE") 2>&1

echo "== VietJack Chemistry QA Pipeline =="
echo "Started at: $(date -Is)"
echo "MAX_PAGES: $MAX_PAGES"
echo "NO_WRITE_RESPONSE_LIMIT: $NO_WRITE_RESPONSE_LIMIT"
echo "RAW_OUTPUT: $RAW_OUTPUT"
echo "PARSED_OUTPUT: $PARSED_OUTPUT"
echo "SFT_OUTPUT: $SFT_OUTPUT"
echo "SFT_AUDIT_OUTPUT: $SFT_AUDIT_OUTPUT"
echo "LOG_FILE: $LOG_FILE"
echo

echo "== 1. Crawl raw HTML =="
.venv/bin/scrapy crawl vietjack_chemistry_qa \
  -a max_pages="$MAX_PAGES" \
  -a no_write_response_limit="$NO_WRITE_RESPONSE_LIMIT" \
  -a output="$RAW_OUTPUT" \
  -s LOG_LEVEL=INFO

echo
echo "== 2. Validate raw JSONL gzip =="
.venv/bin/python Pipeline/Utils/validate_raw_jsonl.py "$RAW_OUTPUT"

echo
echo "== 3. Parse raw HTML to QA JSONL =="
.venv/bin/python Pipeline/Extract/parse_vietjack_chemistry_qa.py \
  "$RAW_OUTPUT" \
  "$PARSED_OUTPUT"

echo
echo "== 4. Build clean SFT JSONL =="
.venv/bin/python Pipeline/Transform/build_sft_from_chemistry_qa.py \
  "$PARSED_OUTPUT" \
  "$SFT_OUTPUT"

echo
echo "== 5. Build audit SFT JSONL, including unanswered records =="
.venv/bin/python Pipeline/Transform/build_sft_from_chemistry_qa.py \
  "$PARSED_OUTPUT" \
  "$SFT_AUDIT_OUTPUT" \
  --include-unanswered

echo
echo "== 6. Output line counts =="
wc -l "$PARSED_OUTPUT" "$SFT_OUTPUT" "$SFT_AUDIT_OUTPUT"

echo
echo "Finished at: $(date -Is)"
