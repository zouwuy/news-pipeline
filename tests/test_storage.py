import csv
import json

import pytest

from crawler.models import NewsItem
from crawler.storage import NewsStorage


def test_save_json_and_csv(tmp_path):
    """测试JSON和CSV存储。"""

    news = [
        NewsItem(
            title="百度新闻测试标题",
            url="https://example.com/news/1",
            source="example.com",
            crawl_time="2026-11-11T16:00:00+08:00",
            keyword="网络安全",
            storage_location="data/raw/sample.html"
        )
    ]

    storage = NewsStorage(tmp_path)

    json_path, csv_path = storage.save(news)

    # 检查文件是否存在
    assert json_path.exists()
    assert csv_path.exists()

    # 检查JSON内容
    with json_path.open(
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    assert len(data) == 1
    assert data[0]["title"] == "百度新闻测试标题"
    assert data[0]["keyword"] == "网络安全"
    assert data[0]["storage_location"] == "data/raw/sample.html"

    # 检查CSV内容
    with csv_path.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 1
    assert rows[0]["title"] == "百度新闻测试标题"
    assert rows[0]["storage_location"] == "data/raw/sample.html"


def test_save_empty_data(tmp_path):
    """测试空数据保护。"""

    storage = NewsStorage(tmp_path)

    with pytest.raises(ValueError):
        storage.save([])


def test_save_requires_storage_location(tmp_path):
    """保存结构化记录时，必须提供可追溯的原始网页路径。"""
    news = [
        NewsItem(
            title="缺少来源路径的测试新闻",
            url="https://example.com/news/2",
            source="example.com",
            crawl_time="2026-11-11T16:00:00+08:00"
        )
    ]

    storage = NewsStorage(tmp_path)
    with pytest.raises(ValueError, match="存储位置"):
        storage.save(news)
