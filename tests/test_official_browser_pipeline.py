"""使用合成榜单页面模拟可见浏览器，无真实联网请求。"""
import json
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from weibo_browser_capture import run_capture
from crawler.weibo_official_parser import OfficialWeiboHotParser
from crawler.weibo_official_storage import save_official_result

SNAPSHOT = ROOT / "fixtures/ranking_browser.html"


class FakeLocator:
    @property
    def first(self):
        return self

    def wait_for(self, timeout):
        return None


class FakePage:
    url = "https://s.weibo.com/top/summary?cate=realtimehot"

    def __init__(self, html, url=None, wait_error=False):
        self.html = html
        self.url = url or self.url
        self.wait_error = wait_error

    def goto(self, *args, **kwargs):
        return None

    def locator(self, _css):
        if self.wait_error:
            raise RuntimeError("验证或加载失败")
        return FakeLocator()

    def content(self):
        return self.html


class FakeBrowser:
    def __init__(self, page):
        self.page = page
        self.closed = False

    def new_page(self):
        return self.page

    def close(self):
        self.closed = True


class FakeContext:
    def __init__(self, page):
        self.browser = FakeBrowser(page)
        self.chromium = self

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def launch(self, **kwargs):
        assert kwargs == {"channel": "chrome", "headless": False}
        return self.browser


def test_full_official_capture_pipeline_offline(tmp_path):
    html = SNAPSHOT.read_text(encoding="utf-8")
    context = FakeContext(FakePage(html))
    assert run_capture(tmp_path, browser_factory=lambda: context, interactive=False) == 0
    assert context.browser.closed
    saved = list((tmp_path / "data/processed/hot/official").glob("*_ranked.json"))
    assert len(saved) == 1
    rows = json.loads(saved[0].read_text(encoding="utf-8"))
    assert len(rows) == 50
    assert [x["rank"] for x in rows] == list(range(1, 51))
    assert rows[0]["title"] == "示例话题一"
    assert rows[0]["acquisition_method"] == "visible_browser"
    assert all((tmp_path / x["storage_location"]).is_file() for x in rows)
    special = list((tmp_path / "data/processed/hot/official").glob("*_special.json"))
    assert len(special) == 1
    assert len(json.loads(special[0].read_text(encoding="utf-8"))) == 3
    assert list((tmp_path / "data/processed/hot/official").glob("*_ranked.csv"))


def test_capture_rejects_incomplete_ranks(tmp_path):
    html = SNAPSHOT.read_text(encoding="utf-8").replace('td-01">1</td>', 'td-01">999</td>', 1)
    assert 'td-01">999</td>' in html
    assert run_capture(tmp_path, browser_factory=lambda: FakeContext(FakePage(html)), interactive=False) == 1
    assert not list((tmp_path / "data/processed/hot/official").glob("*.json"))
    assert list((tmp_path / "data/raw/hot").glob("*.html")), "异常页面也要留取原始证据"


def test_capture_rejects_non_official_url(tmp_path):
    html = SNAPSHOT.read_text(encoding="utf-8")
    assert run_capture(tmp_path, browser_factory=lambda: FakeContext(FakePage(html, "https://example.org/")), interactive=False) == 1
    assert not (tmp_path / "data/processed").exists()


def test_capture_rejects_verification_or_empty_page(tmp_path):
    assert run_capture(tmp_path, browser_factory=lambda: FakeContext(FakePage("<html>验证页</html>", wait_error=True)), interactive=False) == 1


def test_synthetic_browser_snapshot_metadata():
    parsed = OfficialWeiboHotParser().parse(SNAPSHOT.read_text(encoding="utf-8"),
        storage_location="fixtures/ranking_browser.html",
        acquisition_method="visible_browser", crawl_time="2026-11-18T16:09:05+08:00")
    assert parsed["summary"]["ranked_items"] == 50
    assert parsed["summary"]["html_rows"] == 53
    assert parsed["summary"]["pinned_items"] == 1
    assert parsed["summary"]["unranked_items"] == 2
    assert parsed["summary"]["missing_hot_counts"] == 0
    assert parsed["ranked"][0]["hot_count"] == 1038004
    assert parsed["ranked"][0]["crawl_time"] == "2026-11-18T16:09:05+08:00"
    assert parsed["ranked"][0]["acquisition_method"] == "visible_browser"


def test_audit_accepts_legacy_envelope_and_rejects_invalid(tmp_path):
    sys.path.insert(0, str(ROOT / "tools"))
    from audit_data import audit
    path = tmp_path / "data/processed/hot/test.json"
    path.parent.mkdir(parents=True)
    html = tmp_path / "data/raw/hot/test.html"
    html.parent.mkdir(parents=True)
    html.write_text("sample", encoding="utf-8")
    obj = {"ranked_items": [{"storage_location": "data/raw/hot/test.html"}],
           "special_items": [{"title": "无独立存储路径的旧记录"}]}
    path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
    res = audit(tmp_path)
    assert not res["issues"]
    assert res["records"] == 2
    assert res["legacy_special_paths_inferred"] == 1
    path.write_text(json.dumps([{"storage_location": "../not-an-actual-file.html"}]), encoding="utf-8")
    assert audit(tmp_path)["issues"]


def test_cli_official_routes(monkeypatch):
    import app
    import weibo_browser_capture
    import official_weibo_main
    monkeypatch.setattr(weibo_browser_capture, "main", lambda: 0)
    monkeypatch.setattr(official_weibo_main, "main", lambda x: 0 if x == "my_sample.html" else 1)
    assert app.main(["hot"]) == 0
    assert app.main(["hot-official"]) == 0
    assert app.main(["hot-offline", "--input", "my_sample.html"]) == 0


def test_official_parser_keeps_special_types_and_source():
    parsed = OfficialWeiboHotParser().parse(SNAPSHOT.read_text(encoding="utf-8"),
        storage_location="fixtures/ranking_browser.html")
    assert set(r["record_type"] for r in parsed["special"]) == {"pinned", "promoted_or_unranked"}
    assert all(r["data_provider"] == "s.weibo.com" for r in parsed["ranked"] + parsed["special"])
    assert all(r["storage_location"] for r in parsed["ranked"] + parsed["special"])


def test_official_parse_save_fails_cleanly_if_input_missing():
    import official_weibo_main
    assert official_weibo_main.main("data/raw/hot/nonexistent_official_html.html") == 1
