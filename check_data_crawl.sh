gzip -cd "${1:-data/raw/vietjack_qa.jsonl.gz}" \
  | head -n 3 \
  | jq '{url, canonical_url, fetched_at, http_status, content_type, html_length: (.html | length)}'
