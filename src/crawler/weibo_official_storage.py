"""微博官方热搜统一落盘：保留原始HTML路径、普通榜与特殊条目分开保存。"""
import csv
import json
from pathlib import Path


def save_official_result(root: Path, result: dict, name: str) -> dict:
    """输入已经解析并验证的数据，输出两个列表及单独摘要，避免嵌套JSON兼容问题。"""
    root = Path(root)
    out_dir = root / "data/processed/hot/official"
    evidence_dir = root / "evidence"
    out_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)
    paths = {}
    for kind in ("ranked", "special"):
        items = result[kind]
        json_path = out_dir / f"{name}_{kind}.json"
        csv_path = out_dir / f"{name}_{kind}.csv"
        json_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        if items:
            with csv_path.open("w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(items[0]))
                writer.writeheader()
                writer.writerows(items)
        paths[f"{kind}_json"] = json_path
        paths[f"{kind}_csv"] = csv_path if items else None
    summary_path = evidence_dir / f"{name}_summary.json"
    summary_path.write_text(json.dumps(result["summary"], ensure_ascii=False, indent=2), encoding="utf-8")
    paths["summary"] = summary_path
    return paths
