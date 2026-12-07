from datetime import datetime
from pathlib import Path
from time import perf_counter, sleep

from crawler.search_fetcher import (
    SearchFetcher,
    SearchFetchError
)
from crawler.search_parser import SearchParser
from crawler.storage import NewsStorage


def main(keyword=None):
    print("=" * 60)
    print("百度新闻多页采集与去重测试")
    print("=" * 60)

    keyword = (input("请输入关键词：") if keyword is None else keyword).strip()

    if not keyword:
        print("关键词不能为空。")
        return 1

    root = Path(__file__).resolve().parent.parent
    raw_dir = root / "data" / "raw" / "search"
    raw_dir.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )

    fetcher = SearchFetcher()
    parser = SearchParser()

    seen_urls = set()
    all_items = []
    previous_urls = None
    was_partial = False

    start = perf_counter()

    try:
        # 默认最多请求两页
        for page in range(1, 3):

            # 两次请求之间保留间隔
            if page > 1:
                sleep(2)

            print(f"\n正在获取第 {page} 页...")

            try:
                html, final_url = fetcher.fetch(
                    keyword,
                    page=page
                )

            except SearchFetchError as exc:
                print(f"第 {page} 页请求失败：{exc}")
                was_partial = True
                break

            # 保存原始网页
            raw_file = (
                raw_dir /
                f"search_{run_id}_page{page}.html"
            )

            raw_file.write_text(
                html,
                encoding="utf-8"
            )

            # 解析当前页面
            parser.base_url = final_url
            snapshot_relative = raw_file.relative_to(root).as_posix()
            page_items = parser.parse(
                html,
                keyword,
                storage_location=snapshot_relative,
                source_page_url=final_url
            )

            page_urls = {
                item.url for item in page_items
            }

            print(f"当前页解析数量：{len(page_items)}")

            if not page_items:
                print("当前页无有效结果或页面结构变化，停止采集。")
                was_partial = True
                break

            # 检查是否返回了完全相同的一页
            if (
                previous_urls is not None
                and page_urls == previous_urls
            ):
                print("警告：当前页与上一页结果完全相同。")
                print("分页可能未生效，停止采集。")
                was_partial = True
                break

            previous_urls = page_urls

            # 跨页面URL去重
            new_count = 0

            for item in page_items:
                if item.url in seen_urls:
                    continue

                seen_urls.add(item.url)
                all_items.append(item)
                new_count += 1

            print(f"本页新增记录：{new_count}")
            print(f"累计唯一URL：{len(all_items)}")

            print("本页标题预览：")
            for item in page_items[:3]:
                print(f" - {item.title}")

    finally:
        fetcher.close()

    elapsed = perf_counter() - start

    print("\n" + "=" * 60)
    print("多页采集结果统计")
    print("=" * 60)

    print(f"关键词：{keyword}")
    print(f"合并后记录数：{len(all_items)}")
    print(f"总耗时：{elapsed:.3f} 秒")

    if not all_items:
        print("无有效记录，不生成结果文件。")
        return 1

    title_count = len({
        item.title for item in all_items
    })

    print(f"不同标题数量：{title_count}")
    print(f"重复标题数量：{len(all_items) - title_count}")

    storage = NewsStorage(
        root / "data" / "processed" / "search"
    )

    json_path, csv_path = storage.save(all_items)

    print(f"\nJSON：{json_path}")
    print(f"CSV：{csv_path}")

    if was_partial:
        print("\n注意：发生中途停止，仅保存了已成功采集的部分数据。")
        return 2
    print("\n多页采集测试结束。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
