"""主程序的本地集成测试，复用合成页面，避免产生网站请求。"""
import json
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parent.parent


def test_homepage_main_end_to_end(tmp_path,monkeypatch):
    import main as module
    html=(ROOT/'fixtures/home.html').read_text('utf8')
    monkeypatch.setattr(module,'__file__',str(tmp_path/'src'/'main.py'))
    monkeypatch.setattr(module.PageFetcher,'fetch',lambda self,url:html)
    assert module.main()==0
    results=list((tmp_path/'data/processed').glob('*.json'))
    assert len(results)==1
    rows=json.loads(results[0].read_text('utf8'))
    assert len(rows)==16
    assert all((tmp_path/row['storage_location']).is_file() for row in rows)
    assert all(row['source_page_url']=='https://news.baidu.com/' for row in rows)


def test_search_main_end_to_end(tmp_path,monkeypatch):
    import search_main as module
    html=(ROOT/'fixtures/search.html').read_text('utf8')
    monkeypatch.setattr(module,'__file__',str(tmp_path/'src'/'search_main.py'))
    monkeypatch.setattr(module.SearchFetcher,'fetch',lambda self,word:(html,'https://www.baidu.com/s?tn=news'))
    monkeypatch.setattr('builtins.input',lambda _: '无人机')
    assert module.main()==0
    results=list((tmp_path/'data/processed/search').glob('*.json'))
    assert len(results)==1
    rows=json.loads(results[0].read_text('utf8'))
    assert len(rows)==10
    assert all((tmp_path/row['storage_location']).is_file() for row in rows)

