import csv

from datetime import datetime
from pathlib import Path
from urllib.parse import (
    urljoin,
    urlparse,
    urlunparse,
    parse_qsl,
    urlencode
)

from bs4 import BeautifulSoup

from crawler.parser import NewsParser


BASE_URL = "https://news.baidu.com/"

TRACKING_PARAMETERS = {
    "wfr",
    "spm",
    "from_source",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content"
}


def normalize_for_review(href):
    """规范化核验清单中的URL，但不执行新闻类型过滤。"""

    absolute_url = urljoin(BASE_URL, href)
    parsed = urlparse(absolute_url)

    if parsed.scheme not in ("http", "https"):
        return ""

    if not parsed.hostname:
        return ""

    query = [
        (key, value)
        for key, value in parse_qsl(
            parsed.query,
            keep_blank_values=True
        )
        if key.lower() not in TRACKING_PARAMETERS
    ]

    return urlunparse((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        parsed.path,
        parsed.params,
        urlencode(query, doseq=True),
        ""
    ))


def main():
    root = Path(__file__).resolve().parent.parent

    raw_dir = root / "data" / "raw"
    output_dir = root / "data" / "processed"

    output_dir.mkdir(parents=True, exist_ok=True)

    review_file = output_dir / "accuracy_review.csv"

    # 如果清单不存在，生成人工核验清单
    if not review_file.exists():

        snapshots = sorted(
            raw_dir.glob("baidu_news_*.html"),
            key=lambda p: p.stat().st_mtime,
            reverse=True
        )

        if not snapshots:
            print("没有找到带时间戳的网页快照。")
            return

        snapshot = snapshots[0]
        html = snapshot.read_text(encoding="utf-8")

        soup = BeautifulSoup(html, "lxml")

        # 采用比正式解析器更宽泛的候选范围
        anchors = soup.select(
            'li[class^="hdline"] a[href], '
            '#pane-news a[href]'
        )

        parser = NewsParser(BASE_URL)

        extracted_urls = {
            item.url for item in parser.parse(html)
        }

        rows = []
        seen = set()

        for anchor in anchors:

            title = " ".join(anchor.stripped_strings)

            if not title:
                continue

            raw_url = urljoin(
                BASE_URL,
                anchor.get("href", "").strip()
            )

            normalized_url = normalize_for_review(raw_url)

            if not normalized_url or normalized_url in seen:
                continue

            seen.add(normalized_url)

            rows.append({
                "title": title,
                "url": raw_url,
                "normalized_url": normalized_url,
                "parser_extracted": (
                    "1" if normalized_url in extracted_urls else "0"
                ),
                "is_news": "",
                "notes": "",
                "snapshot_file": snapshot.relative_to(root).as_posix()
            })

        fields = [
            "title",
            "url",
            "normalized_url",
            "parser_extracted",
            "is_news",
            "notes",
            "snapshot_file"
        ]

        with review_file.open(
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=fields
            )

            writer.writeheader()
            writer.writerows(rows)

        print("人工核验清单生成成功！")
        print(f"候选链接数量：{len(rows)}")
        print(f"正式解析器提取数量：{len(extracted_urls)}")
        print(f"核验文件：{review_file}")

        print("\n请在Excel中填写 is_news 列：")
        print("1 = 实际新闻文章")
        print("0 = 非新闻链接")

        return

    # 清单已经存在时，读取人工标注结果
    with review_file.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        rows = list(csv.DictReader(file))

    unlabeled = [
        row for row in rows
        if row["is_news"].strip() not in ("0", "1")
    ]

    if unlabeled:
        print("人工核验尚未完成。")
        print(f"剩余未标注记录：{len(unlabeled)}")
        print(f"请编辑：{review_file}")
        return

    snapshot_value = rows[0]["snapshot_file"].strip()
    snapshot_candidate = Path(snapshot_value)
    if snapshot_candidate.is_absolute():
        snapshot = snapshot_candidate
    else:
        snapshot = root / snapshot_candidate

    # 兼容旧版Windows绝对路径记录；优先按文件名在当前项目中恢复。
    if not snapshot.exists():
        snapshot = raw_dir / Path(snapshot_value.replace("\\", "/")).name

    if not snapshot.exists():
        print("原始网页快照不存在，无法进行核验。")
        return

    html = snapshot.read_text(encoding="utf-8")

    parser = NewsParser(BASE_URL)
    extracted = parser.parse(html)

    predicted = {item.url for item in extracted}

    actual = {
        row["normalized_url"]
        for row in rows
        if row["is_news"].strip() == "1"
    }

    tp = len(predicted & actual)
    fp = len(predicted - actual)
    fn = len(actual - predicted)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    print("=" * 55)
    print("百度新闻爬虫准确性评估")
    print("=" * 55)

    print(f"人工确认新闻数：{len(actual)}")
    print(f"程序提取新闻数：{len(predicted)}")
    print(f"正确提取数量 TP：{tp}")
    print(f"误提取数量 FP：{fp}")
    print(f"遗漏数量 FN：{fn}")

    print(f"\nPrecision：{precision:.2%}")
    print(f"Recall：{recall:.2%}")
    print(f"F1-score：{f1:.2%}")

    print("\n评估完成。")


if __name__ == "__main__":
    main()
