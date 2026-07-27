mkdir -p logs

nohup .venv/bin/scrapy crawl vietjack_long_text \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_long_text.jsonl.gz \
  > logs/vietjack_long_text.log 2>&1 &

nohup .venv/bin/scrapy crawl vietjack_qa \
  -a max_pages=50000 \
  -a output=data/raw/vietjack_qa.jsonl.gz \
  > logs/vietjack_qa.log 2>&1 &

# gzip -cd data/raw/vietjack_long_text.jsonl.gz | wc -l
# gzip -cd data/raw/vietjack_qa.jsonl.gz | wc -l
