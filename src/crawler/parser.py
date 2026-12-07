
from datetime import datetime
from urllib.parse import (
    urljoin,
    urlparse,
    urlunparse,
    parse_qsl,
    urlencode
)

from bs4 import BeautifulSoup

from .models import NewsItem


class NewsParser:
    """百度新闻HTML解析器。"""

    # 根据实际网页结构确定的新闻区域
    NEWS_SELECTORS = (
        'li[class^="hdline"] a[href], '
        '#pane-news ul.focuslistnews li a[href]'
    )

    # 需要排除的已识别非新闻链接
    NON_NEWS_TITLES = {
        "北京网站辟谣平台",
        "互联网联合辟谣平台"
    }

    # URL中需要清理的跟踪参数
    TRACKING_PARAMETERS = {
        "wfr",
        "spm",
        "from_source",
        "utm_source",
        "utm_medium",
        "utm_campaign",
        "utm_term",
        "utm_content"
    }

    def __init__(self, base_url):
        self.base_url = base_url

    def normalize_url(self, href):
        """将URL转换为规范形式。"""

        if not isinstance(href, str) or not href.strip():
            return None
        absolute_url = urljoin(self.base_url, href.strip())
        parsed = urlparse(absolute_url)

        # 只允许HTTP和HTTPS链接
        if parsed.scheme not in ("http", "https"):
            return None

        if not parsed.hostname:
            return None

        # 排除百度搜索推荐链接
        if (
            parsed.hostname.lower() in ("baidu.com", "www.baidu.com")
            and parsed.path == "/s"
        ):
            return None

        # 清理跟踪参数
        query = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True
            )
            if key.lower() not in self.TRACKING_PARAMETERS
        ]

        # 去除URL片段
        normalized_url = urlunparse((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path,
            parsed.params,
            urlencode(query, doseq=True),
            ""
        ))

        return normalized_url

    def parse(self, html, keyword="", storage_location="", source_page_url=""):
        """从HTML中提取新闻标题和链接。

        keyword 和 storage_location 用于记录采集上下文，便于结果追溯。
        """

        soup = BeautifulSoup(html, "lxml")

        anchors = soup.select(self.NEWS_SELECTORS)

        news_items = []
        seen_urls = set()

        crawl_time = datetime.now().astimezone().isoformat(
            timespec="seconds"
        )

        for anchor in anchors:

            # 提取新闻标题
            title = " ".join(anchor.stripped_strings)

            if len(title) < 4:
                continue

            if title in self.NON_NEWS_TITLES:
                continue

            # 提取并规范化URL
            href = anchor.get("href", "").strip()

            normalized_url = self.normalize_url(href)

            if normalized_url is None:
                continue

            # 根据规范化URL去重
            if normalized_url in seen_urls:
                continue

            seen_urls.add(normalized_url)

            # 提取新闻来源域名
            source = urlparse(normalized_url).hostname
            source = source.removeprefix("www.")

            # 构造新闻对象
            item = NewsItem(
                title=title,
                url=normalized_url,
                source=source,
                crawl_time=crawl_time,
                keyword=keyword,
                storage_location=storage_location,
                source_page_url=source_page_url or self.base_url
            )

            news_items.append(item)

        return news_items
