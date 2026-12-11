"""CI 影响范围映射；无法可靠归属的改动扩大验证。"""

from pathlib import Path

from tools.ci.dependencies import shared_test_fixture, test_imports

FRONTEND_AREAS = frozenset({
    "accounts", "bulk", "codex", "config", "dashboard", "email", "proxy",
    "registration", "sales", "tasks", "teams",
})
FRONTEND_CONSUMERS = {"accounts": {"bulk"}, "tasks": {"registration"}}
ENTRIES = {f"frontend/src/{area}.ts": area for area in FRONTEND_AREAS if area != "tasks"}
ENTRIES["frontend/src/main.ts"] = "tasks"
BUNDLES = {f"webui/static/task-center/{area}.js": area for area in FRONTEND_AREAS if area != "tasks"}
BUNDLES["webui/static/task-center/task-center.js"] = "tasks"
FRONTEND_API_READERS = {
    "frontend/src/features/accounts/queryAdapter.ts": {"accounts.test.ts", "accounts-import.test.ts"},
    "frontend/src/features/accounts/uiTestSupport.ts": {"accounts.test.ts", "accounts-import.test.ts"},
    "frontend/src/features/teams/contracts.ts": {"teams.test.ts"},
}
PYTHON_NEIGHBORS = {
    "sales": {"sales", "accounts", "bulk", "operations", "storage", "tools"},
    "teams": {"teams", "accounts", "bulk", "codex", "operations", "runtime", "storage"},
    "bulk_operations": {"bulk", "accounts", "teams", "operations", "runtime", "storage", "codex", "integrations"},
    "proxy": {"proxy", "network", "registration", "codex", "accounts", "browser",
              "operations", "runtime", "storage", "integrations", "webui"},
    "email": {"email", "accounts", "registration", "codex", "teams", "integrations",
              "operations", "runtime", "storage", "auth", "config", "rust", "webui"},
    "sms": {"sms", "registration", "codex", "operations", "auth", "runtime"},
}
PYTHON_GROUPS = {
    "storage-operations": {"storage", "operations", "runtime", "webui", "architecture", "contracts", "diagnostics"},
    "accounts-bulk": {"accounts", "bulk", "config", "sales"},
    "registration-codex": {"registration", "codex", "auth", "browser", "network", "rust", "sms"},
    "email-integrations": {"email", "teams", "integrations", "proxy", "tools"},
}


def test_files(path: Path, suite: str) -> list[Path]:
    patterns = ("test_*.py",) if suite == "python" else ("*.test.ts",)
    if path.is_file():
        return [path] if any(path.match(pattern) for pattern in patterns) else []
    return sorted({item for pattern in patterns for item in path.rglob(pattern) if item.is_file()}) if path.is_dir() else []


def python_matrix(root: Path, targets: set[str]) -> dict:
    groups: dict[str, list[str]] = {}
    for target in sorted(targets):
        if any(other != target and Path(other) in Path(target).parents for other in targets):
            continue
        parts = Path(target).parts
        area = parts[1] if len(parts) > 1 else ""
        group = next((key for key, areas in PYTHON_GROUPS.items() if area in areas), "other")
        if test_files(root / target, "python"):
            groups.setdefault(group, []).append(target)
    return {"include": [{"name": key, "paths": values} for key, values in groups.items()]}


def full_selection(root: Path, reasons: list[str], docs: list[str]) -> dict:
    python_files = test_files(root / "tests", "python")
    frontend_files = test_files(root / "frontend/src", "frontend")
    if not python_files or not frontend_files:
        raise ValueError("完整回退也未找到 Python 或前端测试，拒绝零匹配成功")
    # 逐个当前目录分组，也收录今后新增且尚未登记的测试目录。
    targets = {str(Path(*file.relative_to(root).parts[:2])) for file in python_files}
    return {
        "mode": "full", "reasons": reasons, "python_enabled": True,
        "frontend_enabled": True, "docs_enabled": True,
        "python_matrix": python_matrix(root, targets),
        "frontend_targets": ["src"], "docs_paths": docs,
    }


def select_paths(root: Path, paths: list[str], *, full_reason: str | None = None) -> dict:
    paths = sorted(set(paths))
    docs = [path for path in paths if path.lower().endswith(".md")]
    if full_reason:
        return full_selection(root, [full_reason], docs)
    python_targets: set[str] = set()
    frontend_targets: set[str] = set()
    reasons = []
    imports = None
    for path in paths:
        parts = Path(path).parts
        if path in docs:
            continue
        area = None
        if (len(parts) >= 4 and parts[:3] == ("frontend", "src", "features")
                and Path(path).suffix in {".ts", ".vue", ".css"}):
            area = parts[3]
        elif path in ENTRIES:
            area = ENTRIES[path]
        elif path in BUNDLES:
            area = BUNDLES[path]
        if area in FRONTEND_AREAS:
            target = f"src/features/{area}"
            if not test_files(root / "frontend" / target, "frontend"):
                return full_selection(root, [f"领域 {area} 无有效前端测试"], docs)
            frontend_targets.add(target)
            for consumer in FRONTEND_CONSUMERS.get(area, set()):
                candidate = f"src/features/{consumer}"
                if not test_files(root / "frontend" / candidate, "frontend"):
                    return full_selection(root, [f"必需前端消费者 {candidate} 无有效目标"], docs)
                frontend_targets.add(candidate)
            for reader in FRONTEND_API_READERS.get(path, set()):
                candidate = f"src/api/{reader}"
                if not test_files(root / "frontend" / candidate, "frontend"):
                    return full_selection(root, [f"必需 API 消费者 {candidate} 无有效目标"], docs)
                frontend_targets.add(candidate)
            readers = {"tests/architecture/test_task_center_boundaries.py"}
            if path == "frontend/src/features/accounts/queuedActions.ts":
                readers.add("tests/operations/test_account_tasks.py")
            if path.startswith("frontend/src/features/config/") and path.endswith(".css"):
                readers.add("tests/webui/test_dashboard_api.py")
            if path.startswith("webui/static/task-center/"):
                readers.add("tests/webui/test_page_asset_template.py")
            if any(not test_files(root / reader, "python") for reader in readers):
                return full_selection(root, [f"前端领域 {area} 的必需源码门禁无有效目标"], docs)
            python_targets.update(readers)
            reasons.append(f"前端领域 {area}")
            continue
        if len(parts) > 2 and parts[0] == "tests" and parts[1] not in {"conftest.py", "__init__.py"}:
            target = f"tests/{parts[1]}"
            if Path(path).match("test_*.py"):
                try:
                    if imports is None:
                        imports = test_imports(root)
                    if shared_test_fixture(imports, path):
                        return full_selection(root, [f"跨领域测试辅助：{path}"], docs)
                except ValueError:
                    return full_selection(root, ["测试辅助依赖无法可靠归属"], docs)
                if not test_files(root / target, "python"):
                    return full_selection(root, [f"测试领域 {parts[1]} 无有效目标"], docs)
                python_targets.add(target)
                reasons.append(f"Python 测试领域 {parts[1]}")
                continue
        if len(parts) > 2 and parts[0] == "core" and parts[1] in PYTHON_NEIGHBORS:
            area = parts[1]
            primary = "bulk" if area == "bulk_operations" else area
            if not test_files(root / f"tests/{primary}", "python"):
                return full_selection(root, [f"领域 {area} 无有效 Python 测试"], docs)
            neighbors = PYTHON_NEIGHBORS[area] | {"architecture", "contracts"}
            required = {f"tests/{name}" for name in neighbors} | {"tests/tools/test_release_checks.py"}
            if any(not test_files(root / target, "python") for target in required):
                return full_selection(root, [f"后端领域 {area} 的必需消费者无有效目标"], docs)
            python_targets.update(required)
            reasons.append(f"Python 领域 {area} 及相邻调用方")
            continue
        return full_selection(root, [f"共享或未登记路径：{path}"], docs)
    matrix = python_matrix(root, python_targets)
    return {
        "mode": "targeted" if python_targets or frontend_targets else "docs",
        "reasons": sorted(set(reasons)) or ["仅文档改动"],
        "python_enabled": bool(matrix["include"]), "frontend_enabled": bool(frontend_targets),
        "docs_enabled": bool(docs), "python_matrix": matrix,
        "frontend_targets": sorted(frontend_targets), "docs_paths": docs,
    }
