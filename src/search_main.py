from datetime import datetime
from pathlib import Path
from time import perf_counter

from crawler.search_fetcher import (
    SearchFetcher,
    SearchFetchError
)
from crawler.search_parser import SearchParser
from crawler.storage import NewsStorage


def main(keyword=None):
    """百度新闻关键词定向爬虫；可由统一CLI显式传递关键词。"""

    print("=" * 60)
    print("百度新闻关键词定向爬虫 V2")
    print("=" * 60)

    keyword = (input("\n请输入搜索关键词：") if keyword is None else keyword).strip()

    if not keyword:
        print("错误：关键词不能为空。")
        return 1

    start_time = perf_counter()

    root = Path(__file__).resolve().parent.parent

    # 1. 搜索页面获取
    print("\n[1/3] 正在搜索新闻...")

    fetcher = SearchFetcher()

    try:
        html, final_url = fetcher.fetch(keyword)

    except (SearchFetchError, ValueError) as exc:
        print(f"请求失败：{exc}")
        return 1

    finally:
        fetcher.close()

    print(f"搜索请求成功：{final_url}")
    print(f"HTML长度：{len(html)}")

    # 保存原始HTML
    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    raw_dir = root / "data" / "raw" / "search"
    raw_dir.mkdir(parents=True, exist_ok=True)

    raw_file = raw_dir / f"search_{timestamp}.html"
    raw_file.write_text(html, encoding="utf-8")

    # 2. 搜索结果解析
    print("\n[2/3] 正在解析搜索结果...")

    parser = SearchParser(base_url=final_url)
    snapshot_relative = raw_file.relative_to(root).as_posix()
    news_items = parser.parse(
        html,
        keyword,
        storage_location=snapshot_relative,
        source_page_url=final_url
    )

    print(f"解析结果：{len(news_items)} 条")

    if not news_items:
        print("未找到可解析的新闻，请检查HTML结构。")
        print(f"已保存页面：{raw_file}")
        return 1

    # 3. 数据存储
    print("\n[3/3] 正在保存搜索结果...")

    output_dir = (
        root / "data" / "processed" / "search"
    )

    storage = NewsStorage(output_dir)

    json_path, csv_path = storage.save(news_items)

    elapsed = perf_counter() - start_time

    # 4. 结果统计
    print("\n" + "=" * 60)
    print("搜索任务完成")
    print("=" * 60)

    print(f"关键词：{keyword}")
    print(f"新闻数量：{len(news_items)}")
    print(f"运行耗时：{elapsed:.3f} 秒")
    print(f"HTML文件：{raw_file}")
    print(f"JSON文件：{json_path}")
    print(f"CSV文件：{csv_path}")

    # 展示新闻标题
    print("\n【搜索结果预览】")

    for index, item in enumerate(
        news_items, start=1
    ):
        print(f"\n{index}. {item.title}")
        print(f"   {item.url}")

    # 同标题统计
    unique_titles = {
        item.title for item in news_items
    }

    print("\n【去重统计】")
    print(f"不同URL记录：{len(news_items)}")
    print(f"不同标题数量：{len(unique_titles)}")
    print(
        "重复标题数量："
        f"{len(news_items) - len(unique_titles)}"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
