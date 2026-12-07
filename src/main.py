from datetime import datetime
from pathlib import Path
from time import perf_counter

from crawler.fetcher import PageFetcher
from crawler.parser import NewsParser
from crawler.storage import NewsStorage


def main():
    """百度新闻爬虫系统主程序。"""

    start_time = perf_counter()

    project_root = Path(__file__).resolve().parent.parent

    # 百度新闻首页
    url = "https://news.baidu.com/"

    print("=" * 60)
    print("百度新闻实时信息获取与解析系统")
    print("=" * 60)

    # 1. 网页下载
    print("\n[1/3] 正在获取网页...")

    fetcher = PageFetcher(timeout=15)
    html = fetcher.fetch(url)

    if not html:
        print("错误：网页获取失败，系统终止。")
        return 1

    # 保存原始HTML快照
    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    raw_dir = project_root / "data" / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    raw_file = raw_dir / f"baidu_news_{timestamp}.html"

    raw_file.write_text(
        html,
        encoding="utf-8"
    )

    print(f"原始网页已保存：{raw_file}")

    # 2. 新闻解析
    print("\n[2/3] 正在解析新闻信息...")

    parser = NewsParser(base_url=url)
    snapshot_relative = raw_file.relative_to(project_root).as_posix()
    news_items = parser.parse(
        html,
        storage_location=snapshot_relative,
        source_page_url=url
    )

    if not news_items:
        print("错误：未提取到有效新闻记录。")
        return 1

    print(f"成功提取新闻：{len(news_items)} 条")

    # 3. 数据存储
    print("\n[3/3] 正在保存数据...")

    output_dir = project_root / "data" / "processed"

    storage = NewsStorage(output_dir)

    json_path, csv_path = storage.save(news_items)

    elapsed = perf_counter() - start_time

    # 4. 输出运行结果
    print("\n" + "=" * 60)
    print("系统运行完成")
    print("=" * 60)

    print(f"新闻数量：{len(news_items)}")
    print(f"JSON文件：{json_path}")
    print(f"CSV文件：{csv_path}")
    print(f"运行耗时：{elapsed:.3f} 秒")

    print("\n新闻预览：")

    for index, item in enumerate(news_items[:5], start=1):
        print(f"{index}. {item.title}")
        print(f"   URL：{item.url}")

    print("\n首页采集完成。")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
