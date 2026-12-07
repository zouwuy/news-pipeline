
import csv
import json

from datetime import datetime
from pathlib import Path

from .models import NewsItem


class NewsStorage:
    """新闻数据存储模块，支持JSON和CSV格式。"""

    FIELDS = [
        "title",
        "url",
        "source",
        "crawl_time",
        "keyword",
        "storage_location",
        "source_page_url"
    ]

    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def save(self, news_items):
        """将新闻列表同时保存为JSON和CSV。"""

        records = [
            item.to_dict()
            for item in news_items
        ]

        if not records:
            raise ValueError("没有新闻数据，无法保存。")

        missing_locations = [
            index for index, record in enumerate(records, start=1)
            if not record.get("storage_location")
        ]
        if missing_locations:
            raise ValueError(
                "以下新闻记录缺少原始网页存储位置："
                + ", ".join(map(str, missing_locations))
            )

        # 使用精确到微秒的时间戳，避免文件重名
        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        json_path = (
            self.output_dir
            / f"baidu_news_{timestamp}.json"
        )

        csv_path = (
            self.output_dir
            / f"baidu_news_{timestamp}.csv"
        )

        # 保存JSON
        with json_path.open(
            "w",
            encoding="utf-8"
        ) as file:
            json.dump(
                records,
                file,
                ensure_ascii=False,
                indent=4
            )

        # 保存CSV
        with csv_path.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=self.FIELDS
            )

            writer.writeheader()
            writer.writerows(records)

        return json_path, csv_path
