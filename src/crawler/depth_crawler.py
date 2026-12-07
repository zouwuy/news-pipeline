"""受控广度优先二级链接遍历核心（依赖注入，测试不需要网络）。"""
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit
from bs4 import BeautifulSoup

from .url_manager import URLManager


@dataclass(frozen=True)
class CrawledPage:
    url: str
    parent_url: str | None
    depth: int
    title: str
    html: str
    crawl_time: str


class DepthCrawler:
    """链接遍历与网络下载解耦，fetch_html由调用方提供。"""
    def __init__(self, start_url, fetch_html, max_depth=2, max_urls=10,
                 allowed_hosts=None, link_selector='a[href]', max_links_per_page=None):
        self.manager = URLManager(start_url, max_depth=max_depth,
                                  max_urls=max_urls, allowed_hosts=allowed_hosts)
        self.fetch_html = fetch_html
        self.link_selector = link_selector
        if max_links_per_page is not None and max_links_per_page < 1:
            raise ValueError("每页链接上限必须大于0")
        self.max_links_per_page = max_links_per_page

    def iter_pages(self):
        """逐页产出：联网过程中即使中断，上层仍能保留已抓取的网页。"""
        while self.manager.has_pending():
            task = self.manager.next_task()
            html = self.fetch_html(task.url)
            if not isinstance(html, str) or not html.strip():
                raise ValueError(f"网页内容为空：{task.url}")
            soup = BeautifulSoup(html, 'lxml')
            title = soup.title.get_text(' ',strip=True) if soup.title else ''
            page = CrawledPage(
                url=task.url, parent_url=task.parent_url, depth=task.depth,
                title=title, html=html,
                crawl_time=datetime.now().astimezone().isoformat(timespec='seconds'))
            yield page
            if task.depth < self.manager.max_depth:
                count = 0
                for anchor in soup.select(self.link_selector):
                    if self.manager.add(anchor.get('href',''), task.depth+1, task.url):
                        count += 1
                        if self.max_links_per_page is not None and count >= self.max_links_per_page:
                            break

    def crawl(self):
        """返回完成下载的页面列表；离线调用兼容原有接口。"""
        return list(self.iter_pages())
