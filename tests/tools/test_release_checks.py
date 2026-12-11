"""运行时代码不得重新读取历史账号根文件。"""
from pathlib import Path

from tests.tools.release_source_guard import _retired_source_references


def test_runtime_has_no_retired_root_file_io():
    """账号根快照和批次归档都只能作为历史数据，不得重新进入运行时。"""
    project_root = Path(__file__).resolve().parents[2]
    runtime_files = [
        *sorted((project_root / "core").rglob("*.py")),
        *sorted((project_root / "webui").rglob("*.py")),
        project_root / "main.py",
        project_root / "web.py",
        *sorted((project_root / "tools").rglob("*.py")),
    ]
    violations = []
    for path in runtime_files:
        if path.name == "migrate_collections_to_tables.py":
            continue
        text = path.read_text(encoding="utf-8")
        violations.extend(_retired_source_references(path, text, project_root))
    assert violations == [], "retired root-file references: " + ", ".join(violations)


def test_historical_import_exception_does_not_allow_normal_runtime_file_reads():
    root = Path("/fixture")
    path = root / 'core/browser/roxy/profile_binding.py'
    importer = 'def load_historical_profile_bindings():\n    return "注册成功的邮箱.json"\n'
    assert _retired_source_references(path, importer, root) == []
    runtime = '\ndef normal_runtime():\n    return "注册成功的邮箱.json"\n'
    assert _retired_source_references(path, importer + runtime, root) == [f"{path}:注册成功的邮箱.json"]
