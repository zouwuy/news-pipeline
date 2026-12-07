"""新闻采集统一 CLI。hot仅使用微博官网可见Chrome页面，非官方API。"""
import argparse
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description="新闻采集与离线解析")
    parser.add_argument("mode", choices=["home", "search", "pages", "filter", "hot", "hot-official", "hot-offline", "depth-offline", "depth-live", "accuracy"], help="采集或验证模式")
    parser.add_argument("--keyword", default=None, help="搜索/筛选关键词；filter支持中英文逗号分隔")
    parser.add_argument("--input", default=None, help="hot-offline的官方HTML路径")
    parser.add_argument("--max-pages", type=int, default=7, help="depth-live最多采集网页数（默认7）")
    parser.add_argument("--max-depth", type=int, default=2, help="depth-live最大深度（默认2）")
    args = parser.parse_args(argv)
    if args.mode == "home":
        from main import main as run
        return run()
    if args.mode in ("search", "pages", "filter"):
        if args.mode == "search":
            from search_main import main as run
            return run(args.keyword if args.keyword is not None else "无人机")
        if args.mode == "pages":
            from search_pages_preview import main as run
            return run(args.keyword if args.keyword is not None else "无人机")
        from keyword_filter_preview import main as run
        return run(args.keyword if args.keyword is not None else "无人机")
    if args.mode in ("hot", "hot-official"):
        from weibo_browser_capture import main as run
        return run()
    if args.mode == "hot-offline":
        from official_weibo_main import main as run
        return run(args.input)
    if args.mode == "depth-offline":
        from depth_generic_offline import main as run
        return run()
    if args.mode == "depth-live":
        from depth2_live_demo import main as run
        return run(max_pages=args.max_pages, max_depth=args.max_depth)
    if args.mode == "accuracy":
        from evaluate_accuracy import main as run
        return run()
    return 2


if __name__ == "__main__":
    sys.exit(main())
