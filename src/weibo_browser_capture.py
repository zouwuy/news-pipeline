"""可见Chrome获取微博官网当前热搜；正常访问，遇到验证由用户自行完成。

只通过公开网页DOM解析，不使用官方API、不处理Cookie、不绕过安全验证。
输出普通排名与特殊条目两个独立列表，原始网页和元信息可追溯。
"""
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from crawler.weibo_official_parser import OFFICIAL_HOT_URL, OfficialWeiboHotParser
from crawler.weibo_official_storage import save_official_result


def run_capture(project_root=None, browser_factory=None, interactive=True) -> int:
    """browser_factory可注入用于离线端到端测试，不要求测试进程安装Chrome。"""
    root = Path(project_root) if project_root else Path(__file__).resolve().parent.parent
    if browser_factory is None:
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            print("没有安装playwright，请执行 python -m pip install playwright")
            return 2
        browser_factory = sync_playwright

    try:
        with browser_factory() as playwright:
            browser = playwright.chromium.launch(channel="chrome", headless=False)
            try:
                page = browser.new_page()
                try:
                    page.goto(OFFICIAL_HOT_URL, wait_until="domcontentloaded", timeout=25000)
                    try:
                        page.locator("#pl_top_realtimehot tbody tr").first.wait_for(timeout=15000)
                    except Exception:
                        if not interactive:
                            print("未加载官方榜单，停止采集。")
                            return 1
                        print("请检查可见Chrome窗口；如需登录或正常验证，请手动完成。")
                        input("确认已看到微博热搜榜单后按回车；若网站拒绝访问请按Ctrl+C结束：")
                except Exception as exc:
                    print(f"浏览器打开网页失败：{type(exc).__name__}: {exc}")
                    return 1

                address = urlsplit(page.url)
                if address.scheme != "https" or address.hostname != "s.weibo.com" or not address.path.startswith("/top/summary"):
                    print(f"未进入官方热搜页面：{page.url}")
                    return 1

                captured_at = datetime.now().astimezone()
                captured_str = captured_at.isoformat(timespec="seconds")
                timestamp = captured_at.strftime("%Y%m%d_%H%M%S_%f")
                html = page.content()
                raw_dir = root / "data/raw/hot"
                raw_dir.mkdir(parents=True, exist_ok=True)
                snapshot = raw_dir / f"weibo_official_live_{timestamp}.html"
                snapshot.write_text(html, encoding="utf-8")
                relative_snapshot = snapshot.relative_to(root).as_posix()

                try:
                    result = OfficialWeiboHotParser().parse(
                        html,
                        storage_location=relative_snapshot,
                        acquisition_method="visible_browser",
                        crawl_time=captured_str,
                    )
                except ValueError as exc:
                    print(f"官方页面结构异常：{exc}。原始HTML已保存：{snapshot}")
                    return 1

                info = result["summary"]
                ranks = [record["rank"] for record in result["ranked"]]
                if ranks != list(range(1, 51)) or info["missing_hot_counts"] != 0:
                    print(f"热搜榜单不完整：已获取{len(ranks)}名；热度缺失{info['missing_hot_counts']}。保留原始HTML，不标记成功。")
                    return 1

                name = f"weibo_official_live_{timestamp}"
                paths = save_official_result(root, result, name)
                print("=" * 52)
                print("微博官网热搜：可见浏览器采集完成（非官方API）")
                print("普通排名：", info["ranked_items"])
                print("置顶条目：", info["pinned_items"])
                print("其他非排名条目：", info["unranked_items"])
                print("官方页面时间：", info["page_server_time"])
                print("本地采集时间：", captured_str)
                for row in result["ranked"][:10]:
                    print(f"{row['rank']:>2}. {row['title']}  热度={row['hot_count']}")
                print("原始HTML：", snapshot)
                print("普通榜JSON：", paths["ranked_json"])
                print("普通榜CSV：", paths["ranked_csv"])
                print("特殊项JSON：", paths["special_json"])
                print("元数据摘要：", paths["summary"])
                return 0
            finally:
                browser.close()
    except (KeyboardInterrupt, EOFError) as exc:
        print(f"用户中止或无交互输入：{type(exc).__name__}")
        return 1
    except Exception as exc:
        # 仅在CLI与浏览器驱动边界处理外部运行失败，不将失败误报为成功。
        print(f"官方采集未完成：{type(exc).__name__}: {exc}")
        return 1


def main():
    return run_capture()


if __name__ == "__main__":
    raise SystemExit(main())
