"""真实HTTP通用广度优先二级链接抓取：不再人为指定固定三页路线。

默认仅访问教学练习站quotes.toscrape.com；最多7页，每页最多发现2个有效新链接。
检查robots规则，限制域名，低频抓取，拒绝非HTML和跨站重定向。
"""
import json
from datetime import datetime
from pathlib import Path
from time import sleep
from urllib.parse import urlsplit, urljoin
from urllib.robotparser import RobotFileParser

import requests

from crawler.depth_crawler import DepthCrawler

START_URL = "https://quotes.toscrape.com/"
USER_AGENT = "NewsPipeline/1.0 (low frequency)"


class LiveCrawlError(RuntimeError):
    """网页不可采集或发生访问限制，不能当成抓取成功。"""


def check_robots(session, start_url=START_URL):
    """robots.txt不存在返回None；网络或状态不明时不猜测允许。"""
    robots_url = urljoin(start_url, "/robots.txt")
    response = session.get(robots_url, timeout=(6, 15), allow_redirects=True)
    if urlsplit(response.url).hostname != urlsplit(start_url).hostname:
        raise LiveCrawlError("robots.txt被重定向到其他网站")
    if response.status_code == 404:
        return None
    response.raise_for_status()
    robot = RobotFileParser()
    robot.parse(response.text.splitlines())
    return robot


def crawl_live(root, session, start_url=START_URL, max_depth=2,
               max_pages=7, max_links_per_page=2, delay=2,
               sleeper=sleep, check_rules=True):
    """运行受控真实HTTP BFS，并保存每个已获得页面；返回(记录, 是否完成)。

    依赖注入session/sleeper方便完全离线的HTTP接口回归测试。
    """
    root = Path(root)
    if not (0 <= max_depth <= 3 and 1 <= max_pages <= 20 and
            1 <= max_links_per_page <= 5 and delay >= 0):
        raise ValueError("深度[0,3]、页面数[1,20]、每页新链接[1,5]、延时>=0")
    host = urlsplit(start_url).hostname
    if not host or urlsplit(start_url).scheme not in ("https", "http"):
        raise ValueError("非法入口地址")
    session.headers.update({"User-Agent": USER_AGENT})
    robot = check_robots(session, start_url) if check_rules else None
    if robot is not None and robot.crawl_delay(USER_AGENT):
        delay = max(delay, float(robot.crawl_delay(USER_AGENT)))

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    raw_dir = root / "data/raw/depth2_live" / run_id
    out_dir = root / "data/processed/depth2_live"
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    response_info = {}
    attempts = 0

    def fetch_html(requested_url):
        nonlocal attempts
        if robot is not None and not robot.can_fetch(USER_AGENT, requested_url):
            raise LiveCrawlError(f"robots规则不允许：{requested_url}")
        if attempts:
            sleeper(delay)
        attempts += 1
        response = session.get(requested_url, timeout=(6, 15), allow_redirects=True)
        if response.status_code in (403, 429):
            raise LiveCrawlError(f"访问限制：HTTP {response.status_code}")
        response.raise_for_status()
        actual = urlsplit(response.url)
        if actual.scheme not in ("http", "https") or actual.hostname != host:
            raise LiveCrawlError("请求被重定向到非允许网站")
        if "text/html" not in response.headers.get("Content-Type", "").lower():
            raise LiveCrawlError("响应不是HTML")
        response.encoding = response.encoding or response.apparent_encoding or "utf-8"
        html = response.text
        if not html.strip():
            raise LiveCrawlError("响应HTML为空")
        response_info[requested_url] = (response.url, response.status_code)
        return html

    crawler = DepthCrawler(start_url, fetch_html, max_depth=max_depth,
                           max_urls=max_pages, allowed_hosts={host},
                           link_selector="div.quote a[href]",
                           max_links_per_page=max_links_per_page)
    failure = None
    try:
        for index, page in enumerate(crawler.iter_pages(), 1):
            real_url, status = response_info[page.url]
            path = raw_dir / f"page_{index:02d}_depth_{page.depth}.html"
            path.write_text(page.html, encoding="utf-8")
            records.append({
                "url": real_url, "requested_url": page.url,
                "source_page_url": page.parent_url or page.url,
                "parent_url": page.parent_url, "depth": page.depth,
                "title": page.title, "keyword": "二级链接抓取验证",
                "crawl_time": page.crawl_time,
                "storage_location": path.relative_to(root).as_posix(),
                "http_status": status,
            })
            print(f"深度{page.depth} | HTTP {status} | {page.title} | {real_url}")
    except (requests.RequestException, LiveCrawlError, ValueError) as exc:
        failure = f"{type(exc).__name__}: {exc}"
        print(f"本次遍历提前终止：{failure}")

    out_path = out_dir / f"depth2_live_bfs_{run_id}.json"
    out_path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
    depths = [r["depth"] for r in records]
    success = not failure and max(depths, default=-1) >= max_depth
    summary = {
        "run_id": run_id, "start_url": start_url,
        "max_depth": max_depth, "max_pages": max_pages,
        "max_links_per_page": max_links_per_page,
        "successful_pages": len(records), "depths": depths,
        "unique_requested_urls": len({r["requested_url"] for r in records}),
        "status": "success" if success else "incomplete",
        "error": failure,
        "records_file": out_path.relative_to(root).as_posix(),
    }
    evidence = root / "evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    summary_file = evidence / f"depth2_live_bfs_{run_id}_summary.json"
    summary_file.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    return records, summary


def main(max_pages=7, max_depth=2):
    root = Path(__file__).resolve().parent.parent
    session = requests.Session()
    session.trust_env = False
    print("真实HTTP受控广度优先网页遍历：", START_URL)
    try:
        rows, summary = crawl_live(root, session,
                                   max_pages=max_pages, max_depth=max_depth)
    except (requests.RequestException, LiveCrawlError, ValueError) as exc:
        print(f"抓取未开始：{type(exc).__name__}: {exc}")
        return 1
    finally:
        session.close()
    print(f"成功页面：{len(rows)}；实际深度：{summary['depths']}；状态：{summary['status']}")
    print("JSON记录：", summary["records_file"])
    return 0 if summary["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
