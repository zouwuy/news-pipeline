from crawler.parser import NewsParser


SAMPLE_HTML = """
<html>
<body>

<ul>
    <li class="hdline0">
        <strong>
            <a href="http://baijiahao.baidu.com/s?id=123&wfr=content">
                头条新闻测试标题
            </a>
        </strong>
    </li>
</ul>

<div id="pane-news">
    <ul class="ulist focuslistnews">

        <li class="bold-item">
            <a href="http://baijiahao.baidu.com/s?id=123">
                头条新闻测试标题
            </a>
        </li>

        <li>
            <a href="https://news.example.com/article/456">
                第二条新闻测试标题
            </a>
        </li>

        <li>
            <a href="https://www.baidu.com/s?wd=test">
                百度搜索推荐内容
            </a>
        </li>

        <li>
            <a href="https://www.piyao.org.cn/">
                互联网联合辟谣平台
            </a>
        </li>

    </ul>
</div>

</body>
</html>
"""


def test_parse_news():
    parser = NewsParser("https://news.baidu.com/")

    items = parser.parse(SAMPLE_HTML)

    # 两条不同的新闻
    assert len(items) == 2

    assert items[0].title == "头条新闻测试标题"

    # 跟踪参数已经被清理
    assert items[0].url == (
        "http://baijiahao.baidu.com/s?id=123"
    )

    # 重复新闻没有被重复保存
    assert len(set(item.url for item in items)) == 2


def test_empty_html():
    parser = NewsParser("https://news.baidu.com/")

    items = parser.parse("")

    assert items == []


def test_invalid_url():
    parser = NewsParser("https://news.baidu.com/")

    result = parser.normalize_url(
        "javascript:void(0)"
    )

    assert result is None


def test_parse_carries_keyword_and_storage_location():
    """解析结果应保留关键词和原始网页快照相对路径。"""
    parser = NewsParser("https://news.baidu.com/")
    items = parser.parse(
        SAMPLE_HTML,
        keyword="网络安全",
        storage_location="data/raw/sample.html"
    )

    assert items
    assert all(item.keyword == "网络安全" for item in items)
    assert all(
        item.storage_location == "data/raw/sample.html"
        for item in items
    )


def test_empty_href_does_not_resolve_to_news_homepage():
    from crawler.parser import NewsParser
    parser=NewsParser('https://news.baidu.com/')
    assert parser.normalize_url('') is None
    assert parser.normalize_url('   ') is None
