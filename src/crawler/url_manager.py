
from collections import deque
from dataclasses import dataclass
from urllib.parse import urljoin, urlsplit, urlunsplit


@dataclass(frozen=True)
class URLTask:
    """待抓取网页任务。"""
    url: str
    depth: int
    parent_url: str | None = None


class URLManager:
    """URL队列、去重与抓取深度管理。"""

    def __init__(
        self,
        start_url,
        max_depth=2,
        max_urls=10,
        allowed_hosts=None
    ):
        if max_depth < 0 or max_urls < 1:
            raise ValueError("抓取深度或URL数量设置无效")

        self.start_url = start_url
        self.max_depth = max_depth
        self.max_urls = max_urls

        start_host = urlsplit(start_url).hostname

        if not start_host:
            raise ValueError("入口URL无效")

        # 默认只允许抓取入口网站，防止无限扩散
        self.allowed_hosts = (
            {host.lower() for host in allowed_hosts}
            if allowed_hosts is not None
            else {start_host.lower()}
        )

        self.queue = deque()
        self.seen = set()
        self.visited = set()

        if not self.add(start_url, depth=0):
            raise ValueError("入口URL无法加入队列")

    def normalize_url(self, href, parent_url=None):
        """规范化URL，排除无效链接和外部域名。"""

        if not isinstance(href, str) or not href.strip():
            return None

        try:
            absolute = urljoin(
                parent_url or self.start_url,
                href.strip()
            )

            parsed = urlsplit(absolute)

            if parsed.scheme.lower() not in ("http", "https"):
                return None

            if not parsed.hostname:
                return None

            if parsed.username or parsed.password:
                return None

            if (
                parsed.hostname.lower()
                not in self.allowed_hosts
            ):
                return None

            # 去掉锚点，保留可能有意义的查询参数
            normalized = urlunsplit((
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path or "/",
                parsed.query,
                ""
            ))

            return normalized

        except ValueError:
            return None

    def add(self, href, depth, parent_url=None):
        """向待抓取队列加入一个URL。"""

        if (
            not isinstance(depth, int)
            or isinstance(depth, bool)
            or depth < 0
            or depth > self.max_depth
        ):
            return False

        url = self.normalize_url(href, parent_url)

        if not url:
            return False

        if url in self.seen:
            return False

        if len(self.seen) >= self.max_urls:
            return False

        self.seen.add(url)

        self.queue.append(
            URLTask(
                url=url,
                depth=depth,
                parent_url=parent_url
            )
        )

        return True

    def next_task(self):
        """按先进先出顺序取出待抓取任务。"""

        if not self.queue:
            return None

        task = self.queue.popleft()
        self.visited.add(task.url)

        return task

    def has_pending(self):
        return bool(self.queue)
