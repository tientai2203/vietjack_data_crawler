# tmux new -s vietjack_long_text_all_subjects
# cd /root/work/nttai3/vietjack_data_crawler

.venv/bin/scrapy crawl vietjack_long_text_all_subjects \
  -a max_pages=50 \
  -a output=data/raw/vietjack_long_text_all_subjects.jsonl.gz \
  > logs/vietjack_long_text_all_subjects.log 2>&1
