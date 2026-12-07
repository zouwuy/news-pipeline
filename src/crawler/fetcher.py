"""HTTP下载器：区别网络错误、页面类型错误与验证页。"""
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlsplit


class FetchError(RuntimeError):
    """未成功获得期望网页。"""


def decode_html(response):
    """优先使用声明的UTF编码，兼容不规范网页及测试替身。"""
    content = getattr(response, "content", None)
    if isinstance(content, bytes):
        # 优先在字节层识别UTF-8，避免把正常UTF-8误当成西欧编码
        for enc in ("utf-8-sig", "gb18030"):
            try:
                return content.decode(enc)
            except UnicodeError:
                pass
        return content.decode("utf-8", errors="replace")
    return response.text


def has_verification(html):
    """仅明确异常提示才判定验证页；不把正常零结果误作验证。"""
    soup = BeautifulSoup(html, "lxml")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    txt = soup.get_text(" ", strip=True)[:1500]
    markers = ("百度安全验证", "请输入验证码", "请完成验证", "网络异常，请稍后", "访问过于频繁")
    return any(word in title or (len(html) < 12000 and word in txt) for word in markers)


class PageFetcher:
    """下载新闻首页；保留旧fetch()的HTML/None接口。"""
    def __init__(self, timeout=15, trust_env=True):
        self.timeout = timeout
        self.trust_env = trust_env
        self.headers = {"User-Agent": "NewsPipeline/1.0"}

    def fetch_checked(self, url, expected_host="news.baidu.com"):
        session = requests.Session()
        session.trust_env = self.trust_env
        session.headers.update(self.headers)
        try:
            response = session.get(url, timeout=self.timeout, allow_redirects=True)
            response.raise_for_status()
            actual_host = (urlsplit(response.url).hostname or "").lower()
            if expected_host and actual_host != expected_host:
                raise FetchError(f"网页跳转至非预期域名：{actual_host}")
            if "html" not in response.headers.get("Content-Type", "").lower():
                raise FetchError("返回内容不是HTML网页")
            html = decode_html(response)
            if has_verification(html):
                raise FetchError("遇到安全验证/访问限制页面，停止采集")
            return html
        except requests.RequestException as error:
            raise FetchError(f"网络请求失败：{error}") from error
        finally:
            session.close()

    def fetch(self, url):
        try:
            html = self.fetch_checked(url)
            print("请求成功：HTML已获取")
            return html
        except FetchError as error:
            print(f"网页获取失败：{error}")
            return None
