import scrapy


class RawHtmlItem(scrapy.Item):
    url = scrapy.Field()
    canonical_url = scrapy.Field()
    fetched_at = scrapy.Field()
    http_status = scrapy.Field()
    content_type = scrapy.Field()
    body_sha256 = scrapy.Field()
    html = scrapy.Field()
