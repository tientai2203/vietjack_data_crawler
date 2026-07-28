# tmux new -s vietjack_all_subjects
# cd /root/work/nttai3/vietjack_data_crawler

mkdir -p logs data/raw

.venv/bin/scrapy crawl vietjack_all_subjects \
  -a max_pages=50 \
  -a output=data/raw/vietjack_all_subjects.jsonl.gz \
  2>&1 | tee -a logs/vietjack_all_subjects.log
