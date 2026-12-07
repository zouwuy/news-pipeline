import importlib.util
from pathlib import Path


def load_script():
    src = Path(__file__).resolve().parent.parent / "tools/verify_manifest.py"
    spec = importlib.util.spec_from_file_location("news_verify_manifest", src)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_detects_modified_and_missing_files(tmp_path):
    module = load_script()
    file = tmp_path / "src/app.py"
    file.parent.mkdir(parents=True)
    file.write_text("original", encoding="utf-8")
    assert module.write_manifest(tmp_path) == 1
    assert module.verify_manifest(tmp_path)["issues"] == []
    file.write_text("changed", encoding="utf-8")
    assert "不匹配" in module.verify_manifest(tmp_path)["issues"][0]
    file.unlink()
    assert "缺失" in module.verify_manifest(tmp_path)["issues"][0]
