"""检查所有历史/现行JSON是否能追溯到原始HTML，不联网，不修改数据。"""
import json
from pathlib import Path


def records_from_json(doc, name):
    """兼容普通记录数组及2026-11-18旧版浏览器采集的嵌套JSON。"""
    if isinstance(doc, list):
        return doc
    if isinstance(doc, dict) and isinstance(doc.get("ranked_items"), list) and isinstance(doc.get("special_items"), list):
        return doc["ranked_items"] + doc["special_items"]
    raise ValueError(f"{name}: 未识别的JSON记录结构（不是记录列表或受支持的历史封装格式）")


def audit(project_root):
    root = Path(project_root).resolve()
    files = sorted((root / "data/processed").rglob("*.json"))
    issues, count, envelopes, inferred_legacy_paths = [], 0, 0, 0
    for file in files:
        try:
            doc = json.loads(file.read_text(encoding="utf-8-sig"))
            rows = records_from_json(doc, file.name)
        except (OSError, ValueError, UnicodeError) as exc:
            issues.append(f"{file.name}: {exc}")
            continue
        if isinstance(doc, dict):
            envelopes += 1
        legacy_source_path = ""
        legacy_rank_count = 0
        if isinstance(doc, dict):
            legacy_rank_count = len(doc["ranked_items"])
            legacy_source_path = (doc["ranked_items"][0].get("storage_location", "")
                                  if doc["ranked_items"] else "")
        for index, item in enumerate(rows, start=1):
            count += 1
            if not isinstance(item, dict):
                issues.append(f"{file.name}: 第{index}条不是JSON对象")
                continue
            loc = item.get("storage_location", "")
            if not loc and isinstance(doc, dict) and index > legacy_rank_count and legacy_source_path:
                # 旧版采集脚本的特殊项未包含路径；其与排名榜来自同一原始HTML。
                # 仅审计时引用同一次输出的已知文件，不改写历史记录。
                loc = legacy_source_path
                inferred_legacy_paths += 1
            if not isinstance(loc, str) or not loc.strip():
                if "depth2_demo" not in file.parts:
                    issues.append(f"{file.name}: 第{index}条缺少storage_location")
                continue
            # 防止绝对路径、盘符路径、路径穿越导致误检到项目外文件。
            rel = Path(loc.replace("\\", "/"))
            if not rel.parts or rel.is_absolute() or ":" in rel.parts[0]:
                issues.append(f"{file.name}: 第{index}条存储位置不是相对路径：{loc}")
                continue
            target = (root / rel).resolve()
            if not target.is_relative_to(root) or not target.is_file():
                issues.append(f"{file.name}: 第{index}条找不到原始文件：{loc}")
    return {"json_files": len(files), "records": count, "legacy_envelopes": envelopes, "legacy_special_paths_inferred": inferred_legacy_paths, "issues": issues}


def main():
    root = Path(__file__).resolve().parent.parent
    result = audit(root)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["issues"] else 0

if __name__ == "__main__":
    raise SystemExit(main())
