import pytest

from crawler.models import NewsItem
from crawler.filter import NewsFilter


def create_news(title):
    return NewsItem(
        title=title,
        url=f"https://example.com/{len(title)}",
        source="example.com",
        crawl_time="2026-11-11T16:00:00+08:00"
    )


def test_keyword_filter():
    """测试多个关键词的匹配。"""

    news = [
        create_news("人工智能技术发展"),
        create_news("第九届进博会开幕"),
        create_news("国际安全形势分析"),
        create_news("体育赛事新闻")
    ]

    news_filter = NewsFilter([
        "人工智能",
        "进博"
    ])

    results = news_filter.filter(news)

    assert len(results) == 2

    assert results[0].keyword == "人工智能"
    assert results[1].keyword == "进博"


def test_multiple_keywords_in_one_title():
    """测试一条新闻匹配多个关键词。"""

    news = [
        create_news("人工智能与网络安全技术")
    ]

    news_filter = NewsFilter([
        "人工智能",
        "网络安全"
    ])

    results = news_filter.filter(news)

    assert len(results) == 1
    assert results[0].keyword == "人工智能、网络安全"


def test_no_matching_news():
    """测试没有匹配结果的情况。"""

    news = [
        create_news("体育赛事新闻")
    ]

    news_filter = NewsFilter(["无人机"])

    assert news_filter.filter(news) == []


def test_empty_keywords():
    """测试空关键词保护。"""

    with pytest.raises(ValueError):
        NewsFilter(["", "  "])


def test_original_news_unchanged():
    """验证过滤操作不修改原始对象。"""

    item = create_news("人工智能技术发展")

    news_filter = NewsFilter(["人工智能"])
    results = news_filter.filter([item])

    assert item.keyword == ""
    assert results[0].keyword == "人工智能"
