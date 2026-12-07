"""统一入口显式传参，不应再借助替换builtins.input的方式运行。"""
import app
import search_main
import search_pages_preview
import keyword_filter_preview
import depth2_live_demo


def test_keyword_pass_through(monkeypatch):
    called = {}
    monkeypatch.setattr(search_main, "main", lambda k=None: called.setdefault("search", k) and 0)
    monkeypatch.setattr(search_pages_preview, "main", lambda k=None: called.setdefault("pages", k) and 0)
    monkeypatch.setattr(keyword_filter_preview, "main", lambda k=None: called.setdefault("filter", k) and 0)
    assert app.main(["search", "--keyword", "无人机"]) == 0
    assert app.main(["pages", "--keyword", "低空经济"]) == 0
    assert app.main(["filter", "--keyword", "示例话题一,亚太"]) == 0
    assert called == {"search": "无人机", "pages": "低空经济", "filter": "示例话题一,亚太"}


def test_depth_live_limits_pass_through(monkeypatch):
    called = {}
    def fake_main(max_pages=7, max_depth=2):
        called.update(pages=max_pages, depth=max_depth)
        return 0
    monkeypatch.setattr(depth2_live_demo, "main", fake_main)
    assert app.main(["depth-live", "--max-pages", "9", "--max-depth", "2"]) == 0
    assert called == {"pages": 9, "depth": 2}


def test_search_and_filter_reject_blank_keyword():
    assert search_main.main(" ") == 1
    assert search_pages_preview.main(" ") == 1
    assert keyword_filter_preview.main(" ") == 1
