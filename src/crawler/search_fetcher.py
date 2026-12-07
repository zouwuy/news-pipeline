import requests
from .fetcher import decode_html, has_verification

class SearchFetchError(RuntimeError):
    """搜索页面获取失败。"""


class SearchFetcher:
    """百度新闻关键词搜索页面下载器。"""

    SEARCH_URL = "https://www.baidu.com/s"

    def __init__(self, timeout=(10, 20), trust_env=False):
        self.timeout = timeout

        # 此搜索模块直连，不使用系统环境代理
        self.session = requests.Session()
        self.session.trust_env = trust_env

        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"
        })

    def fetch(self, keyword, page=1):
        """搜索关键词，返回HTML及最终URL。"""

        keyword = keyword.strip()

        if not keyword:
            raise ValueError("搜索关键词不能为空。")

        if (
            not isinstance(page, int)
            or isinstance(page, bool)
            or not 1 <= page <= 3
        ):
            raise ValueError("页码必须是1到3之间的整数。")

        params = {
            "wd": keyword,
            "tn": "news",
            "rtt": "1",
            "bsst": "1",
            "cl": "2",
            "pn": (page - 1) * 10
        }

        try:
            response = self.session.get(
                self.SEARCH_URL,
                params=params,
                timeout=self.timeout,
                allow_redirects=True
            )

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "html" not in content_type:
                raise SearchFetchError(
                    f"返回的不是HTML：{content_type}"
                )
            
            html = decode_html(response)
            if has_verification(html):
                raise SearchFetchError("百度返回安全验证页面，停止采集")
            from urllib.parse import urlsplit
            if (urlsplit(response.url).hostname or "").lower() != "www.baidu.com":
                raise SearchFetchError("搜索页面发生非预期跳转")
            return html, response.url


        except requests.RequestException as exc:
            raise SearchFetchError(
                f"搜索请求失败：{exc}"
            ) from exc

    def close(self):
        """关闭网络会话。"""
        self.session.close()
