from crawler.depth_crawler import DepthCrawler

PAGES={
 'https://demo.example/start':'<title>入口</title><a href="/p1">一</a><a href="/p2">二</a><a href="/p1#hash">重复</a><a href="https://evil.example/">外部</a>',
 'https://demo.example/p1':'<title>第一层A</title><a href="/p3">三级</a>',
 'https://demo.example/p2':'<title>第一层B</title><a href="/p3">重复目标</a>',
 'https://demo.example/p3':'<title>第二层</title><a href="/too-deep">不得访问</a>'
}


def test_bfs_multi_link_depth_and_dedup():
    calls=[]
    def fetch(url): calls.append(url);return PAGES[url]
    c=DepthCrawler('https://demo.example/start',fetch,max_depth=2,max_urls=8)
    pages=c.crawl()
    assert [p.depth for p in pages]==[0,1,1,2]
    assert calls==['https://demo.example/start','https://demo.example/p1','https://demo.example/p2','https://demo.example/p3']
    assert pages[-1].parent_url=='https://demo.example/p1'
    assert len(c.manager.seen)==4


def test_depth_crawler_cap():
    c=DepthCrawler('https://demo.example/start',PAGES.__getitem__,max_depth=2,max_urls=2)
    assert len(c.crawl())==2


def test_zero_html_is_error():
    import pytest
    c=DepthCrawler('https://demo.example/start',lambda _:'')
    with pytest.raises(ValueError,match='为空'):c.crawl()
