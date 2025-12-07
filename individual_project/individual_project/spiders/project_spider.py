import os
import scrapy
from urllib.parse import urlparse
from scrapy.linkextractors import LinkExtractor


class Project(scrapy.Spider):
    name = "project"

    def __init__(self, start_url=None, max_pages=None, max_depth=None, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if not start_url:
            raise ValueError("You must provide a start_url (e.g. -a start_url=https://en.wikipedia.org/wiki/Python)")

        if max_pages is not None:
            self.max_pages = int(max_pages)
        if max_depth is not None:
            self.max_depth = int(max_depth)

        self.output_dir = 'individual_project/html'
        self.start_urls = [start_url]
        self.pages_crawled = 0
        self.crawled = set()

        parsed = urlparse(start_url)
        self.start_domain = parsed.netloc  # should be en.wikipedia.org

        os.makedirs(self.output_dir, exist_ok=True)

    def parse(self, response):
        from os import listdir

        title = response.css("title::text").get()
        if self.pages_crawled >= self.max_pages:
            raise scrapy.exceptions.CloseSpider('Max pages reached')

        current_depth = response.meta.get("depth", 0)

        if title + '.html' not in listdir(self.output_dir):
            self.save_html(response)
            self.pages_crawled += 1

        if current_depth >= self.max_depth:
            return

        link_extractor = LinkExtractor()
        links = link_extractor.extract_links(response)

        for link in links:
            if self.pages_crawled >= self.max_pages:
                raise scrapy.exceptions.CloseSpider('Max pages reached')

            parsed = urlparse(link.url)

            # MUST be exactly en.wikipedia.org
            if parsed.netloc != "en.wikipedia.org":
                continue

            # MUST begin with /wiki/
            if not parsed.path.startswith("/wiki/"):
                continue

            # MUST NOT contain namespace colon (e.g., Help:, Talk:, File:)
            # Article pages do not contain ':' except URL encoding
            if ":" in parsed.path.split("/wiki/")[1]:
                continue

            yield scrapy.Request(
                url=link.url,
                callback=self.parse,
                meta={"depth": current_depth + 1},
            )

    def save_html(self, response):
        title = response.css("title::text").get()
        filename = f"{title}.html"
        filepath = os.path.join(self.output_dir, filename)
        with open(filepath, "wb") as f:
            f.write(response.body)
            print(f'saved "{title}" at {filepath}')
