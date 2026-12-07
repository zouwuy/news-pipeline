from pathlib import Path
from crawler.parser import NewsParser
from crawler.search_parser import SearchParser
ROOT=Path(__file__).resolve().parent.parent


def test_baidu_homepage_synthetic_snapshot():
    html=(ROOT/'fixtures/home.html').read_text('utf8')
    items=NewsParser('https://news.baidu.com/').parse(html)
    assert len(items)==16
    assert all(item.title and item.url.startswith('http') for item in items)


def test_baidu_search_snapshot():
    html=(ROOT/'fixtures/search.html').read_text('utf8')
    items=SearchParser().parse(html,'无人机')
    assert len(items)==10
    assert all('无人机' in item.title for item in items)
