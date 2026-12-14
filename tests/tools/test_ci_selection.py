"""通过真实 Git 差异验证 CI 选择范围，避免漏跑与空目标成功。"""

import json

import pytest

from tests.tools.ci_fixtures import (
    FRONTEND_FILES,
    PYTHON_FILES,
    commit,
    covered,
    git,
    python_paths,
    repository,
    select,
    write,
)


def assert_full(root, result):
    assert result["mode"] == "full"
    assert result["python_enabled"] is True
    assert result["frontend_enabled"] is True
    assert covered(root, python_paths(result), PYTHON_FILES) == PYTHON_FILES
    assert covered(root / "frontend", result["frontend_targets"], FRONTEND_FILES) == FRONTEND_FILES
    assert result["reasons"] and all(isinstance(reason, str) for reason in result["reasons"])


def test_documents_only_skip_code_suites(tmp_path):
    root, base = repository(tmp_path)
    write(root, "docs/guide.md", "# 使用说明\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "docs"
    assert result["docs_enabled"] is True
    assert result["docs_paths"] == ["docs/guide.md"]
    assert result["python_enabled"] is False
    assert result["frontend_enabled"] is False
    assert result["python_matrix"] == {"include": []}
    assert result["frontend_targets"] == []


def test_sales_component_selects_current_frontend_domain(tmp_path):
    root, base = repository(tmp_path)
    write(root, "frontend/src/features/sales/SalesTable.vue", "changed\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert result["python_enabled"] is True
    assert "tests/architecture/test_task_center_boundaries.py" in covered(
        root, python_paths(result), PYTHON_FILES
    )
    assert result["frontend_enabled"] is True
    assert covered(root / "frontend", result["frontend_targets"], FRONTEND_FILES) == {
        "src/features/sales/SalesPage.test.ts"
    }


@pytest.mark.parametrize("path", ["frontend/src/main.ts", "webui/static/task-center/task-center.js"])
def test_task_entry_and_bundle_use_verified_vite_name(tmp_path, path):
    root, _ = repository(tmp_path)
    write(root, "frontend/src/features/tasks/TaskCenter.test.ts", "test('task', () => {});\n")
    base = commit(root, "task fixture")
    write(root, path, "entry change\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert "src/features/tasks" in result["frontend_targets"]


@pytest.mark.parametrize("path", ["frontend/src/api/client.ts", "contracts/api.json"])
def test_shared_api_and_contract_expand_both_suites(tmp_path, path):
    root, base = repository(tmp_path)
    write(root, path, "shared change\n")
    commit(root)
    assert_full(root, select(root, base))


@pytest.mark.parametrize("path", [
    "unmapped/new.dat", ".github/workflows/ci.yml", "frontend/package-lock.json",
    "tools/ci/check_storage_access.py", "tools/ci/storage_access/reviewed_api.json",
    "tools/ci/storage_access/public_api.json", "tools/ci/run_storage_guard.py",
])
def test_unknown_workflow_and_dependency_changes_fall_back_full(tmp_path, path):
    root, base = repository(tmp_path)
    write(root, path)
    commit(root)
    assert_full(root, select(root, base))


@pytest.mark.parametrize("base_kind", ["empty_diff", "missing_history", "missing_base"])
def test_no_reliable_diff_falls_back_full(tmp_path, base_kind):
    root, base = repository(tmp_path)
    selected_base = {"empty_diff": base, "missing_history": "1" * 40, "missing_base": ""}[base_kind]
    assert_full(root, select(root, selected_base))


def test_manual_full_overrides_documents_only(tmp_path):
    root, base = repository(tmp_path)
    write(root, "README.md", "# Changed\n")
    commit(root)
    assert_full(root, select(root, base, extra=("--full",)))


def test_test_support_module_expands_instead_of_assuming_same_directory_consumers(tmp_path):
    root, base = repository(tmp_path)
    write(root, "tests/sales/shared_support.py", "shared fixture change\n")
    commit(root)
    assert_full(root, select(root, base))


def test_full_fallback_with_zero_python_tests_fails(tmp_path):
    root, base = repository(tmp_path, python_tests=False)
    write(root, "contracts/api.json", "shared change\n")
    commit(root)
    result = select(root, base, success=False)
    assert result.returncode != 0
    assert "测试" in result.stderr or "test" in result.stderr.lower()


def test_rename_selects_old_and_new_frontend_domains(tmp_path):
    root, base = repository(tmp_path)
    git(root, "mv", "frontend/src/features/sales/SalesTable.vue", "frontend/src/features/accounts/MovedTable.vue")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert covered(root / "frontend", result["frontend_targets"], FRONTEND_FILES) == {
        "src/features/sales/SalesPage.test.ts",
        "src/features/accounts/AccountsPageShell.test.ts",
        "src/features/bulk/BulkCreate.test.ts",
    }


def test_deleted_domain_uses_only_current_execution_targets(tmp_path):
    root, base = repository(tmp_path)
    (root / "frontend/src/features/sales/SalesTable.vue").unlink()
    (root / "frontend/src/features/sales/SalesPage.test.ts").unlink()
    commit(root)
    result = select(root, base)
    remaining = FRONTEND_FILES - {"src/features/sales/SalesPage.test.ts"}
    assert result["mode"] == "full"
    assert covered(root / "frontend", result["frontend_targets"], remaining) == remaining


def test_domain_with_no_matching_tests_falls_back_full_suite(tmp_path):
    root, base = repository(tmp_path)
    (root / "frontend/src/features/sales/SalesPage.test.ts").unlink()
    commit(root, "remove fixture domain test")
    base = git(root, "rev-parse", "HEAD")
    write(root, "frontend/src/features/sales/SalesTable.vue", "changed\n")
    commit(root)
    result = select(root, base)
    remaining = FRONTEND_FILES - {"src/features/sales/SalesPage.test.ts"}
    assert result["mode"] == "full"
    assert result["frontend_enabled"] is True
    assert covered(root / "frontend", result["frontend_targets"], remaining) == remaining


def test_full_fallback_with_zero_frontend_tests_fails(tmp_path):
    root, base = repository(tmp_path, frontend_tests=False)
    write(root, "frontend/src/features/sales/SalesTable.vue", "changed\n")
    commit(root)
    result = select(root, base, success=False)
    assert result.returncode != 0
    assert "can't open file" not in result.stderr, "必须运行选择器并由目标校验拒绝"
    assert "test" in (result.stdout + result.stderr).lower() or "测试" in result.stdout + result.stderr


def test_github_outputs_encode_arrays_and_booleans_without_line_injection(tmp_path):
    root, base = repository(tmp_path)
    path = "docs/guide\ninjected=true.md"
    write(root, path, "# 使用说明\n")
    commit(root)
    output = root.parent / "github-output"
    result = select(root, base, extra=("--github-output", str(output)))
    rows = dict(line.split("=", 1) for line in output.read_text().splitlines())
    assert set(rows) == set(result)
    assert rows["mode"] == "docs"
    for key in set(result) - {"mode"}:
        assert json.loads(rows[key]) == result[key]
    assert rows["python_enabled"] == "false"
    assert rows["docs_enabled"] == "true"
    assert result["docs_paths"] == [path]
