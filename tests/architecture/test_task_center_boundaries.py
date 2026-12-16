"""约束新任务中心接缝，防止业务重新进入页面全局状态或 HTTP 查询入口。"""
from __future__ import annotations

import ast
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[2]


def test_query_service_has_no_http_or_execution_dependency():
    tree = ast.parse((ROOT / "core/operations/query_service.py").read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith(("webui", "flask", "main"))
        if isinstance(node, ast.Import):
            assert all(not alias.name.startswith(("webui", "flask", "main")) for alias in node.names)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr not in {"retry_job", "request_cancel", "terminate", "submit", "enqueue"}


def test_legacy_static_js_and_templates_are_retired():
    assert not (ROOT / "webui/static/js").exists()
    assert not (ROOT / "webui/static/task-center").exists()
    assert not (ROOT / "webui/static/css").exists()
    assert not (ROOT / "webui/templates/login.html").exists()
    assert not (ROOT / "webui/templates/partials").exists()
    assert not (ROOT / "frontend/asset_sources").exists()
    assert not (ROOT / "frontend/scripts/generate_classic_assets.py").exists()


def test_frontend_features_access_http_only_through_client():
    for folder in ("features", "components", "app"):
        for path in (ROOT / "frontend/src" / folder).rglob("*"):
            if path.suffix not in {".ts", ".vue"} or ".test." in path.name:
                continue
            source = path.read_text()
            assert not re.search(r"\bfetch\s*\(|XMLHttpRequest|window\.(?:ACCOUNTS|PAGERS)|\bACCOUNT_TASKS\b", source), path


def test_only_one_task_center_mount_and_no_retired_task_dom():
    index_source = (ROOT / "webui/templates/index.html").read_text()
    assert index_source.count('id="app"') == 1
    assert 'id="accountTaskLogPanel"' not in index_source
    assert 'id="accountTasksBody"' not in index_source
    panel_source = (ROOT / "frontend/src/app/panels/TaskCenterPanel.vue").read_text()
    assert 'id="task-center-root"' not in panel_source
    shell_source = (ROOT / "frontend/src/app/ConsoleShell.vue").read_text()
    assert shell_source.count('id="task-center-root"') == 1
