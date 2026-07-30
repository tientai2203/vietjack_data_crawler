#!/usr/bin/env bash
set -euo pipefail

SUBJECT="${SUBJECT:-geography}"
MAX_PAGES="${MAX_PAGES:-5000}"
NO_WRITE_RESPONSE_LIMIT="${NO_WRITE_RESPONSE_LIMIT:-1000}"

case "$SUBJECT" in
  geography|geo|dia-ly|dia_ly)
    SUBJECT_SLUG="geography"
    PIPELINE_SCRIPT="./run_geography_qa_5000_pipeline.sh"
    ;;
  history|his|lich-su|lich_su)
    SUBJECT_SLUG="history"
    PIPELINE_SCRIPT="./run_history_qa_5000_pipeline.sh"
    ;;
  biology|bio|sinh-hoc|sinh_hoc)
    SUBJECT_SLUG="biology"
    PIPELINE_SCRIPT="./run_biology_qa_5000_pipeline.sh"
    ;;
  physics|phy|vat-ly|vat_ly|vat-li|vat_li)
    SUBJECT_SLUG="physics"
    PIPELINE_SCRIPT="./run_physics_qa_5000_pipeline.sh"
    ;;
  chemistry|chem|hoa-hoc|hoa_hoc)
    SUBJECT_SLUG="chemistry"
    PIPELINE_SCRIPT="./run_chemistry_qa_5000_pipeline.sh"
    ;;
  *)
    echo "Unsupported SUBJECT: $SUBJECT"
    echo "Use SUBJECT=geography, SUBJECT=history, SUBJECT=biology, SUBJECT=physics, or SUBJECT=chemistry"
    exit 1
    ;;
esac

SESSION_NAME="${SESSION_NAME:-vietjack_${SUBJECT_SLUG}_qa_${MAX_PAGES}}"

if ! command -v tmux >/dev/null 2>&1; then
  echo "tmux is not installed or not in PATH"
  exit 1
fi

if [ ! -x "$PIPELINE_SCRIPT" ]; then
  echo "Pipeline script is not executable: $PIPELINE_SCRIPT"
  echo "Run: chmod +x $PIPELINE_SCRIPT"
  exit 1
fi

mkdir -p logs

if tmux has-session -t "$SESSION_NAME" 2>/dev/null; then
  echo "tmux session already exists: $SESSION_NAME"
  echo "Attach with: tmux attach -t $SESSION_NAME"
  exit 0
fi

printf -v WORKDIR_Q "%q" "$PWD"
printf -v MAX_PAGES_Q "%q" "$MAX_PAGES"
printf -v PIPELINE_SCRIPT_Q "%q" "$PIPELINE_SCRIPT"

ENV_ARGS=("MAX_PAGES=$MAX_PAGES" "NO_WRITE_RESPONSE_LIMIT=$NO_WRITE_RESPONSE_LIMIT")
for name in RAW_OUTPUT PARSED_OUTPUT SFT_OUTPUT SFT_AUDIT_OUTPUT LOG_FILE; do
  if [ -n "${!name:-}" ]; then
    ENV_ARGS+=("$name=${!name}")
  fi
done

CMD="cd ${WORKDIR_Q} && env"
for item in "${ENV_ARGS[@]}"; do
  printf -v ITEM_Q "%q" "$item"
  CMD+=" ${ITEM_Q}"
done
CMD+=" ${PIPELINE_SCRIPT_Q}"

tmux new-session -d -s "$SESSION_NAME" "$CMD"

echo "Started tmux session: $SESSION_NAME"
echo "Subject: $SUBJECT_SLUG"
echo "Max pages: $MAX_PAGES"
echo "Attach: tmux attach -t $SESSION_NAME"
echo "Detach from tmux: Ctrl-b then d"
echo "List sessions: tmux ls"
echo "Stop session: tmux kill-session -t $SESSION_NAME"
echo "Logs: ls -t logs/vietjack_${SUBJECT_SLUG}_qa_${MAX_PAGES}_pipeline_*.log | head -1"
