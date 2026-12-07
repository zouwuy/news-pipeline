"""真实HTTP遍历逻辑的离线注入测试（不会发起外网请求）。"""
import json
from pathlib import Path

from crawler.depth_crawler import DepthCrawler
from depth2_live_demo import crawl_live


START = "https://quotes.toscrape.com/"


class FakeResponse:
    def __init__(self, url, text, status=200, content_type="text/html"):
        self.url, self.text, self.status_code = url, text, status
        self.headers = {"Content-Type": content_type}
        self.encoding = "utf-8"
        self.apparent_encoding = "utf-8"

    def raise_for_status(self):
        if self.status_code >= 400:
            raise ValueError("HTTP error")


class FakeSession:
    def __init__(self, pages):
        self.pages = pages
        self.headers = {}
        self.requested = []

    def get(self, url, **kwargs):
        self.requested.append(url)
        return self.pages[url]


def html(*hrefs):
    links = "".join(f'<a href="{href}">topic</a>' for href in hrefs)
    return f'<html><head><title>sample</title></head><body><div class="quote">{links}</div></body></html>'


def test_bfs_auto_discovers_multiple_real_links():
    docs = {
        START: html("/author/one", "/tag/change", "/login"),
        START + "author/one": html("/tag/author-topic"),
        START + "tag/change": html("/tag/change-topic"),
        START + "tag/author-topic": html(),
        START + "tag/change-topic": html(),
    }
    fetches = []
    def fetch(url):
        fetches.append(url)
        return docs[url]
    crawler = DepthCrawler(START, fetch, max_depth=2, max_urls=7,
                           max_links_per_page=2, link_selector="div.quote a[href]")
    pages = crawler.crawl()
    assert [x.depth for x in pages] == [0, 1, 1, 2, 2]
    assert len({x.url for x in pages}) == 5
    assert all(x.parent_url is None or x.parent_url in fetches for x in pages)
    assert START + "login" not in fetches  # 单页最多2个新链接


def test_live_bfs_persists_multiple_pages_and_provenance(tmp_path):
    docs = {
        START: html("/author/one", "/tag/change"),
        START + "author/one": html("/tag/author-topic"),
        START + "tag/change": html("/tag/change-topic"),
        START + "tag/author-topic": html(),
        START + "tag/change-topic": html(),
    }
    session = FakeSession({u: FakeResponse(u, h) for u, h in docs.items()})
    delays = []
    records, summary = crawl_live(tmp_path, session, max_depth=2,
                                  max_pages=7, delay=0.01,
                                  sleeper=delays.append, check_rules=False)
    assert summary["status"] == "success"
    assert [r["depth"] for r in records] == [0, 1, 1, 2, 2]
    assert len(delays) == 4
    assert len(session.requested) == 5
    assert all((tmp_path / r["storage_location"]).is_file() for r in records)
    assert len({r["storage_location"] for r in records}) == 5
    assert all(r["http_status"] == 200 for r in records)
    p = tmp_path / summary["records_file"]
    assert len(json.loads(p.read_text(encoding="utf-8"))) == 5
    assert len(list((tmp_path / "evidence").glob("*summary.json"))) == 1


def test_live_bfs_rejects_external_redirect_preserves_partial(tmp_path):
    docs = {
        START: FakeResponse(START, html("/tag/change")),
        START + "tag/change": FakeResponse("https://elsewhere.example/home", html()),
    }
    session = FakeSession(docs)
    records, summary = crawl_live(tmp_path, session, max_pages=5,
                                  delay=0, sleeper=lambda _: None,
                                  check_rules=False)
    assert len(records) == 1
    assert summary["status"] == "incomplete"
    assert "重定向" in summary["error"]
    assert (tmp_path / summary["records_file"]).is_file()


def test_live_bfs_rejects_non_html(tmp_path):
    docs = {START: FakeResponse(START, "{}", content_type="application/json")}
    records, summary = crawl_live(tmp_path, FakeSession(docs),
                                  check_rules=False, delay=0)
    assert not records
    assert summary["status"] == "incomplete"
    assert "不是HTML" in summary["error"]


def test_depth_crawler_rejects_bad_page_link_limit():
    try:
        DepthCrawler(START, lambda _: html(), max_links_per_page=0)
    except ValueError:
        pass
    else:
        raise AssertionError("应拒绝非正整数链接上限")
