"""CI 黑盒测试使用的真实 Git 仓库与子进程辅助。"""

import json
import os
import subprocess
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
SELECTOR = PROJECT_ROOT / "tools/ci/select_tests.py"
RUNNER = PROJECT_ROOT / "tools/ci/run_tests.py"
PYTHON_AREAS = (
    "accounts", "architecture", "auth", "browser", "bulk", "codex", "config",
    "contracts", "diagnostics", "email", "integrations", "network", "operations",
    "proxy", "registration", "runtime", "rust", "sales", "sms", "storage",
    "teams", "tools", "webui",
)
PYTHON_FILES = {f"tests/{area}/test_fixture.py" for area in PYTHON_AREAS} | {
    "tests/sales/test_sales_service.py",
    "tests/accounts/test_account_search.py",
    "tests/architecture/test_task_center_boundaries.py",
    "tests/operations/test_account_tasks.py",
    "tests/tools/test_release_checks.py",
    "tests/webui/test_dashboard_api.py",
    "tests/webui/test_page_asset_template.py",
}
FRONTEND_FILES = {
    "src/features/sales/SalesPage.test.ts",
    "src/features/accounts/AccountsPageShell.test.ts",
    "src/features/bulk/BulkCreate.test.ts",
    "src/features/codex/CodexTable.test.ts",
    "src/features/config/ConfigPage.test.ts",
    "src/features/dashboard/DashboardPage.test.ts",
    "src/features/email/EmailPageShell.test.ts",
    "src/features/proxy/ProxyPool.test.ts",
    "src/features/registration/RegistrationPage.test.ts",
    "src/features/tasks/TaskCenter.test.ts",
    "src/features/teams/TeamsPage.test.ts",
    "src/api/accounts.test.ts",
    "src/api/accounts-import.test.ts",
    "src/api/client.test.ts",
    "src/api/teams.test.ts",
}


def write(root, path, text="fixture\n"):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target


def git(root, *args):
    result = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
    )
    return result.stdout.strip()


def commit(root, message="fixture"):
    git(root, "add", "-A")
    git(root, "commit", "-qm", message)
    return git(root, "rev-parse", "HEAD")


def repository(tmp_path, *, python_tests=True, frontend_tests=True):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "CI fixture")
    for path in (
        "README.md",
        "frontend/src/features/sales/SalesTable.vue",
        "frontend/src/features/accounts/AccountsTable.vue",
        "frontend/src/api/client.ts",
        "contracts/api.json",
        "core/sales/service.py",
    ):
        write(root, path)
    if python_tests:
        for path in PYTHON_FILES:
            write(root, path, "def test_fixture():\n    assert True\n")
    if frontend_tests:
        for path in FRONTEND_FILES:
            write(root, f"frontend/{path}", "test('fixture', () => {});\n")
    return root, commit(root, "base")


def cli(script, args, *, root, env=None):
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def select(root, base, *, extra=(), success=True, head="HEAD"):
    output = root.parent / "selection.json"
    result = cli(
        SELECTOR,
        ["--root", str(root), "--base", base, "--head", head, "--output", str(output), *extra],
        root=root,
    )
    if not success:
        return result
    assert result.returncode == 0, f"selector CLI 失败: {result.stderr}"
    return json.loads(output.read_text(encoding="utf-8"))


def python_paths(selection):
    return [path for row in selection["python_matrix"]["include"] for path in row["paths"]]


def covered(root, targets, candidates):
    matched = set()
    for target in targets:
        path = root / target
        assert path.exists(), f"执行路径不存在: {target}"
        assert not Path(target).is_absolute()
        assert root.resolve() in path.resolve().parents or path.resolve() == root.resolve()
        for candidate in candidates:
            item = root / candidate
            if item == path or path in item.parents:
                matched.add(candidate)
    return matched


def runner(root, suite, targets, *, env=None):
    return cli(
        RUNNER,
        ["--root", str(root), "--suite", suite, "--targets", json.dumps(targets)],
        root=root,
        env=env,
    )


def subprocess_environment(root):
    return dict(os.environ, CI_CAPTURE=str(root / "captured.json"))


def capture_tool(root, path, *, returncode=0, executable=False):
    body = (
        f"#!{sys.executable}\n"
        "import json, os, sys\n"
        "from pathlib import Path\n"
        "Path(os.environ['CI_CAPTURE']).write_text(json.dumps(sys.argv[1:]))\n"
        f"raise SystemExit({returncode})\n"
    )
    tool = write(root, path, body)
    if executable:
        tool.chmod(0o755)
    return tool
