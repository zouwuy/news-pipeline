import re
from datetime import datetime
from pathlib import Path

from crawler.fetcher import PageFetcher
from crawler.parser import NewsParser
from crawler.filter import NewsFilter
from crawler.storage import NewsStorage


def main(raw_keywords=None):
    root = Path(__file__).resolve().parent.parent

    print("=" * 60)
    print("百度新闻关键词筛选系统")
    print("=" * 60)

    # 用户输入关键词
    if raw_keywords is None:
        raw_keywords = input("\n请输入关键词（多个关键词用逗号分隔）：")

    keywords = [
        item.strip()
        for item in re.split(r"[,，、]+", raw_keywords)
        if item.strip()
    ]

    if not keywords:
        print("错误：至少输入一个关键词。")
        return 1

    # 获取最新百度新闻网页
    url = "https://news.baidu.com/"

    fetcher = PageFetcher(timeout=15)
    html = fetcher.fetch(url)

    if not html:
        print("网页获取失败。")
        return 1

    # 保存原始网页，确保筛选结果能够追溯到数据来源。
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    raw_dir = root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = raw_dir / f"baidu_news_keyword_{timestamp}.html"
    raw_file.write_text(html, encoding="utf-8")
    snapshot_relative = raw_file.relative_to(root).as_posix()
    print(f"原始网页：{raw_file}")

    # 解析新闻，并记录本次筛选的关键词和原始网页位置。
    parser = NewsParser(url)
    news_items = parser.parse(
        html,
        keyword="、".join(keywords),
        storage_location=snapshot_relative,
        source_page_url=url
    )

    print(f"\n获取新闻：{len(news_items)} 条")

    # 输出本次实际获取的新闻标题
    print("\n【本次获取的全部新闻标题】")

    for index, item in enumerate(news_items, start=1):
        print(f"{index}. {item.title}")

    # 统计每个关键词的独立匹配数量
    print("\n【关键词匹配情况】")

    for keyword in keywords:
        count = sum(
            keyword.casefold() in item.title.casefold()
            for item in news_items
        )

        print(f"关键词「{keyword}」：匹配 {count} 条")

    # 关键词筛选
    news_filter = NewsFilter(keywords)
    results = news_filter.filter(news_items)

    print(f"匹配新闻：{len(results)} 条")

    for index, item in enumerate(results, start=1):
        print(f"\n{index}. {item.title}")
        print(f"关键词：{item.keyword}")
        print(f"链接：{item.url}")

    # 保存结果
    if results:
        output_dir = root / "data" / "processed"

        storage = NewsStorage(output_dir)
        json_path, csv_path = storage.save(results)

        print("\n结果保存成功：")
        print(f"JSON：{json_path}")
        print(f"CSV：{csv_path}")
    else:
        print("\n没有匹配的新闻，不生成空结果文件。")
    return 0


if __name__ == "__main__":
    main()
