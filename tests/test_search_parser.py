from crawler.search_parser import SearchParser


SAMPLE_HTML = """
<html>
<body>

<div class="result-op c-container" id="1">
    <h3 class="news-title_1YtI1">
        <a href="http://baijiahao.baidu.com/s?id=123&wfr=spider&for=pc">
            中小型纯太阳能<em>无人机</em>首飞成功
        </a>
    </h3>
</div>

<div class="result-op c-container" id="2">
    <h3>
        <a href="https://example.com/news/456">
            无人机创新应用大会即将举行
        </a>
    </h3>
</div>

<div class="result-op c-container" id="3">
    <h3>
        <a href="http://baijiahao.baidu.com/s?id=123">
            中小型纯太阳能无人机首飞成功
        </a>
    </h3>
</div>

<div class="result-op c-container" id="4">
    <h3>
        <a href="javascript:void(0)">
            无效新闻链接测试
        </a>
    </h3>
</div>

<div class="other-section">
    <h3>
        <a href="https://example.com/navigation">
            网站导航，不是搜索结果
        </a>
    </h3>
</div>

</body>
</html>
"""


def test_search_news_extraction():
    """测试搜索结果提取。"""

    parser = SearchParser()

    items = parser.parse(SAMPLE_HTML, "无人机")

    assert len(items) == 2

    assert items[0].title == (
        "中小型纯太阳能无人机首飞成功"
    )

    assert items[0].keyword == "无人机"


def test_url_normalization():
    """测试URL跟踪参数清理。"""

    parser = SearchParser()

    url = parser.normalize_url(
        "http://baijiahao.baidu.com/s?id=123"
        "&wfr=spider&for=pc"
    )

    assert url == (
        "http://baijiahao.baidu.com/s?id=123"
    )


def test_duplicate_removal():
    """测试重复URL排除。"""

    parser = SearchParser()

    items = parser.parse(SAMPLE_HTML, "无人机")

    urls = [item.url for item in items]

    assert len(urls) == len(set(urls))


def test_empty_search_page():
    """测试空HTML处理。"""

    parser = SearchParser()

    assert parser.parse("", "无人机") == []
    assert parser.parse("<html></html>", "无人机") == []


def test_search_parser_carries_storage_location():
    """搜索结果应记录对应搜索结果页的本地快照路径。"""
    parser = SearchParser()
    items = parser.parse(
        SAMPLE_HTML,
        "无人机",
        storage_location="data/raw/search/page1.html"
    )

    assert items
    assert all(
        item.storage_location == "data/raw/search/page1.html"
        for item in items
    )
