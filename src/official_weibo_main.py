"""解析人工保存的微博官方HTML（离线），与浏览器实时入口共用解析器。"""
from pathlib import Path
from datetime import datetime
from crawler.weibo_official_parser import OfficialWeiboHotParser
from crawler.weibo_official_storage import save_official_result


def main(input_path=None):
    root = Path(__file__).resolve().parent.parent
    path = Path(input_path) if input_path else Path("fixtures/ranking.html")
    if not path.is_absolute():
        path = root / path
    if not path.is_file():
        print(f"找不到官方HTML：{path}")
        return 1
    try:
        storage_location = path.relative_to(root).as_posix()
        result = OfficialWeiboHotParser().parse(path.read_text(encoding="utf-8-sig"), storage_location=storage_location)
        info = result["summary"]
        ranks = [row["rank"] for row in result["ranked"]]
        if ranks != list(range(1, 51)) or info["missing_hot_counts"]:
            print("该HTML不是完整的50条官方榜单，不将其作为完整采集结果。")
            return 1
        name = path.stem + "_offline_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        paths = save_official_result(root, result, name)
    except (OSError, ValueError) as exc:
        print(f"官方HTML离线解析失败：{exc}")
        return 1
    print(f"榜单 HTML 离线解析成功：排名{info['ranked_items']}、置顶{info['pinned_items']}、其他非排名{info['unranked_items']}")
    print(f"页面服务端时间：{info['page_server_time']}")
    print(f"JSON：{paths['ranked_json']}")
    print("离线结果仅对应输入文件，默认示例使用合成数据。")
    return 0


if __name__ == "__main__":
    import argparse
    cli = argparse.ArgumentParser()
    cli.add_argument("--input", default=None)
    args = cli.parse_args()
    raise SystemExit(main(args.input))
