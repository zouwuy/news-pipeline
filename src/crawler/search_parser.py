
import re
from datetime import datetime
from urllib.parse import (
    parse_qsl,
    urlencode,
    urljoin,
    urlparse,
)

from bs4 import BeautifulSoup

from .models import NewsItem


class SearchParser:
    """百度新闻关键词搜索结果解析器。"""

    RESULT_SELECTOR = "div.result-op.c-container"

    TRACKING_PARAMS = {
        "wfr",
        "spm",
        "utm_source",
        "utm_medium",
        "utm_campaign",
    }

    def __init__(self, base_url="https://www.baidu.com/"):
        self.base_url = base_url

    def normalize_url(self, href):
        """规范化新闻链接，删除已知跟踪参数。"""

        if not href or not href.strip():
            return None

        absolute_url = urljoin(self.base_url, href.strip())
        parsed = urlparse(absolute_url)

        if parsed.scheme not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        # 排除指回百度搜索结果页的链接
        if (
            parsed.hostname.lower() in
            ("www.baidu.com", "baidu.com")
            and parsed.path == "/s"
        ):
            return None

        clean_params = []

        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True
        ):
            lower_key = key.lower()

            if lower_key in self.TRACKING_PARAMS:
                continue

            # 百度百家号的来源追踪参数
            if (
                parsed.hostname.lower() == "baijiahao.baidu.com"
                and lower_key == "for"
                and value == "pc"
            ):
                continue

            clean_params.append((key, value))

        normalized = parsed._replace(
            query=urlencode(clean_params, doseq=True),
            fragment=""
        )

        return normalized.geturl()

    def parse(self, html, keyword, storage_location="", source_page_url=""):
        """解析搜索结果，返回NewsItem列表并记录原始网页位置。"""

        if not html:
            return []

        soup = BeautifulSoup(html, "lxml")

        containers = soup.select(self.RESULT_SELECTOR)

        items = []
        seen_urls = set()

        crawl_time = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        for container in containers:

            anchor = container.select_one("h3 a[href]")

            if anchor is None:
                continue

            # 保留HTML文本原有的空格，合并多余空白
            title = re.sub(
                r"\s+",
                " ",
                anchor.get_text("", strip=False)
            ).strip()

            if len(title) < 4:
                continue

            url = self.normalize_url(
                anchor.get("href", "")
            )

            if not url or url in seen_urls:
                continue

            seen_urls.add(url)

            source = urlparse(url).hostname or ""

            item = NewsItem(
                title=title,
                url=url,
                source=source,
                crawl_time=crawl_time,
                keyword=keyword,
                storage_location=storage_location,
                source_page_url=source_page_url or self.base_url
            )

            items.append(item)

        return items
