"""交付文件SHA-256清单：默认只验旧文件，新采集文件不会导致失败。

python tools/verify_manifest.py         # 核验交付时文件
python tools/verify_manifest.py --write # 维护者在打包前重新生成
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "evidence/MANIFEST_SHA256.json"
SKIP_DIRS = {".venv", ".git", ".pytest_cache", "__pycache__", "htmlcov"}
SKIP_NAMES = {".coverage", ".DS_Store", "Thumbs.db"}


def included_files(root):
    root = Path(root)
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if set(relative.parts) & SKIP_DIRS or path.name in SKIP_NAMES or path.suffix in (".pyc", ".pyo"):
            continue
        if relative.as_posix() == "evidence/MANIFEST_SHA256.json":
            continue
        yield path


def entry(root, path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return {"path": path.relative_to(root).as_posix(), "sha256": digest.hexdigest(), "bytes": path.stat().st_size}


def write_manifest(root=ROOT, dest=None):
    root = Path(root)
    dest = Path(dest) if dest else root / "evidence/MANIFEST_SHA256.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    rows = [entry(root, path) for path in included_files(root) if path != dest]
    dest.write_text(json.dumps({"algorithm": "SHA-256", "files": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    return len(rows)


def verify_manifest(root=ROOT, src=None):
    root = Path(root)
    src = Path(src) if src else root / "evidence/MANIFEST_SHA256.json"
    manifest = json.loads(src.read_text(encoding="utf-8"))
    if manifest.get("algorithm") != "SHA-256":
        return {"checked": 0, "issues": ["不支持的清单算法"]}
    issues = []
    count = 0
    for item in manifest["files"]:
        path = (root / item["path"]).resolve()
        if not path.is_relative_to(root.resolve()) or not path.is_file():
            issues.append(f"缺失或越界：{item['path']}")
            continue
        actual = entry(root, path)
        count += 1
        if actual["sha256"] != item["sha256"] or actual["bytes"] != item["bytes"]:
            issues.append(f"哈希或大小不匹配：{item['path']}")
    return {"checked": count, "issues": issues}


def main():
    parser = argparse.ArgumentParser(description="校验交付文件SHA-256")
    parser.add_argument("--write", action="store_true", help="重新生成清单，只有打包维护者使用")
    args = parser.parse_args()
    if args.write:
        print(f"已生成SHA-256清单：{write_manifest()}个文件")
        return 0
    result = verify_manifest()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
