# tmux new -s vietjack_long_text
cd /root/work/nttai3/vietjack_data_crawler
.venv/bin/scrapy crawl vietjack_long_text \
  -a max_pages=500000 \
  -a output=data/raw/vietjack_long_text.jsonl.gz \
  > logs/vietjack_long_text.log 2>&1