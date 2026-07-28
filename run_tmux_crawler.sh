#!/usr/bin/env bash
set -euo pipefail

SESSION_NAME="${SESSION_NAME:-vietjack_all_subjects}"
MAX_PAGES="${MAX_PAGES:-50000}"
MIN_TEXT_CHARS="${MIN_TEXT_CHARS:-1200}"
OUTPUT="${OUTPUT:-data/raw/vietjack_all_subjects.jsonl.gz}"
LOG_FILE="${LOG_FILE:-logs/vietjack_all_subjects.log}"

mkdir -p "$(dirname "$OUTPUT")" "$(dirname "$LOG_FILE")"

if tmux has-session -t "$SESSION_NAME" 2>/dev/null; then
  echo "tmux session already exists: $SESSION_NAME"
  echo "Attach with: tmux attach -t $SESSION_NAME"
  exit 0
fi

CMD=".venv/bin/scrapy crawl vietjack_all_subjects -a min_text_chars=${MIN_TEXT_CHARS} -a output=${OUTPUT}"
if [ -n "$MAX_PAGES" ]; then
  CMD="$CMD -a max_pages=${MAX_PAGES}"
fi
CMD="$CMD 2>&1 | tee -a ${LOG_FILE}"

tmux new-session -d -s "$SESSION_NAME" "$CMD"

echo "Started tmux session: $SESSION_NAME"
echo "Attach: tmux attach -t $SESSION_NAME"
echo "Log: tail -f $LOG_FILE"
