gzip -cd "${1:-data/raw/vietjack_long_text_all_subjects.jsonl.gz}" \
  | head -n 3 \
  | jq '{url, canonical_url, fetched_at, http_status, content_type, html_length: (.html | length)}'
