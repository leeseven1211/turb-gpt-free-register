"""以真实 Git 边界重现独立审查发现的漏测风险。"""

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


FRONTEND_AREAS = (
    "accounts", "bulk", "codex", "config", "dashboard", "email", "proxy",
    "registration", "sales", "tasks", "teams",
)
ARCHITECTURE_READER = "tests/architecture/test_task_center_boundaries.py"
RELEASE_READER = "tests/tools/test_release_checks.py"


@pytest.mark.parametrize("area", FRONTEND_AREAS)
@pytest.mark.parametrize("extension", ["ts", "vue"])
def test_feature_source_always_runs_existing_architecture_reader(tmp_path, area, extension):
    root, base = repository(tmp_path)
    write(root, f"frontend/src/features/{area}/Changed.{extension}")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert ARCHITECTURE_READER in covered(root, python_paths(result), PYTHON_FILES)


@pytest.mark.parametrize("area", ["sales", "teams", "bulk_operations", "proxy", "email", "sms"])
def test_registered_core_source_always_runs_existing_release_guard(tmp_path, area):
    root, base = repository(tmp_path)
    write(root, f"core/{area}/changed.py")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert RELEASE_READER in covered(root, python_paths(result), PYTHON_FILES)


@pytest.mark.parametrize("provider,consumer,symbol", [
    ("runtime/test_support.py", "integrations/test_consumer.py", "FakeThread"),
    ("runtime/test_periodic_lifecycle.py", "integrations/test_sub2api_jobs.py", "FakeThread"),
    ("auth/test_sentinel_maintenance.py", "webui/test_sentinel_maintenance_api.py", "WorkerConsumer"),
    ("email/test_email_frontend_loading.py", "registration/test_roxy_email_cf_handoff.py", "_Clock"),
])
def test_cross_domain_test_fixture_import_falls_back_full(tmp_path, provider, consumer, symbol):
    root, _ = repository(tmp_path)
    module = "tests." + provider.removesuffix(".py").replace("/", ".")
    write(root, f"tests/{provider}", f"class {symbol}:\n    value = 1\n")
    write(root, f"tests/{consumer}", f"from {module} import {symbol}\n")
    base = commit(root, "cross-domain fixture")
    write(root, f"tests/{provider}", f"class {symbol}:\n    value = 2\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "full"
    assert f"tests/{consumer}" in covered(root, python_paths(result), {f"tests/{consumer}"})


def test_same_domain_test_fixture_import_keeps_targeted_scope(tmp_path):
    root, _ = repository(tmp_path)
    write(root, "tests/runtime/test_support.py", "class FakeThread:\n    value = 1\n")
    write(root, "tests/runtime/test_consumer.py", "from tests.runtime.test_support import FakeThread\n")
    base = commit(root, "same-domain fixture")
    write(root, "tests/runtime/test_support.py", "class FakeThread:\n    value = 2\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "targeted"
    assert "tests/runtime/test_consumer.py" in covered(
        root, python_paths(result), {"tests/runtime/test_consumer.py"}
    )
    assert result["frontend_enabled"] is False


def test_root_test_package_fixture_import_falls_back_full(tmp_path):
    root, _ = repository(tmp_path)
    write(root, "tests/runtime/test_support.py", "class FakeThread:\n    value = 1\n")
    write(root, "tests/__init__.py", "from tests.runtime.test_support import FakeThread\n")
    base = commit(root, "global fixture")
    write(root, "tests/runtime/test_support.py", "class FakeThread:\n    value = 2\n")
    commit(root)
    assert select(root, base)["mode"] == "full"


@pytest.mark.parametrize("path", [
    "webui/static/task-center/task-center.css",
    "webui/static/task-center/sales.css",
    "webui/static/task-center/sales.weird",
    "frontend/src/sales.weird",
    "frontend/src/sales.js",
])
def test_shared_artifact_and_unknown_entry_extension_fall_back_full(tmp_path, path):
    root, base = repository(tmp_path)
    write(root, path)
    commit(root)
    assert select(root, base)["mode"] == "full"


def test_domain_with_only_js_tests_cannot_satisfy_vitest_include(tmp_path):
    root, _ = repository(tmp_path)
    (root / "frontend/src/features/sales/SalesPage.test.ts").unlink()
    write(root, "frontend/src/features/sales/SalesPage.test.js", "test('ignored', () => {});\n")
    base = commit(root, "only ignored JS test in sales")
    write(root, "frontend/src/features/sales/SalesTable.vue", "source change\n")
    commit(root)
    result = select(root, base)
    assert result["mode"] == "full"
    remaining = FRONTEND_FILES - {"src/features/sales/SalesPage.test.ts"}
    assert covered(root / "frontend", result["frontend_targets"], remaining) == remaining


def test_complete_frontend_with_only_js_tests_must_fail(tmp_path):
    root, _ = repository(tmp_path, frontend_tests=False)
    write(root, "frontend/src/features/sales/SalesPage.test.js", "test('ignored', () => {});\n")
    base = commit(root, "only ignored JS tests")
    write(root, "contracts/api.json", "shared change\n")
    commit(root)
    result = select(root, base, success=False)
    assert result.returncode != 0
    assert "测试" in result.stderr or "test" in result.stderr.lower()


@pytest.mark.parametrize("source,required", [
    ("frontend/src/features/accounts/queryAdapter.ts", "frontend/src/api/accounts.test.ts"),
    ("frontend/src/features/accounts/queryAdapter.ts", "frontend/src/api/accounts-import.test.ts"),
    ("frontend/src/features/teams/contracts.ts", "frontend/src/api/teams.test.ts"),
    ("frontend/src/features/accounts/queuedActions.ts", "tests/operations/test_account_tasks.py"),
    ("frontend/src/features/config/styles/navigation.css", "tests/webui/test_dashboard_api.py"),
    ("webui/static/task-center/sales.js", "tests/webui/test_page_asset_template.py"),
    ("frontend/src/features/sales/SalesTable.vue", ARCHITECTURE_READER),
    ("core/teams/changed.py", RELEASE_READER),
])
def test_missing_registered_reader_falls_back_full(tmp_path, source, required):
    root, _ = repository(tmp_path)
    (root / required).unlink()
    base = commit(root, "required reader absent")
    write(root, source, "source change\n")
    commit(root)
    assert select(root, base)["mode"] == "full"


def test_shared_frontend_test_support_change_falls_back_full(tmp_path):
    root, base = repository(tmp_path)
    write(root, "frontend/tests/support/accounts/uiTestSupport.ts", "support change\n")
    commit(root)
    assert select(root, base)["mode"] == "full"


@pytest.mark.parametrize("source,required", [
    ("frontend/src/features/accounts/AccountsTable.vue", "frontend/src/features/bulk"),
    ("frontend/src/features/tasks/TaskTable.vue", "frontend/src/features/registration"),
    ("core/teams/changed.py", "tests/codex"),
    ("core/teams/changed.py", "tests/architecture"),
    ("core/teams/changed.py", "tests/contracts"),
])
@pytest.mark.parametrize("missing", [False, True], ids=["zero-matches", "missing"])
def test_required_consumer_needs_existing_matching_tests(tmp_path, source, required, missing):
    root, _ = repository(tmp_path)
    target = root / required
    for file in sorted(target.iterdir()):
        assert file.is_file(), f"fixture目录必须扁平: {file}"
        file.unlink()
    if missing:
        target.rmdir()
    else:
        write(root, f"{required}/notes.txt", "no matching tests\n")
    base = commit(root, "required consumer unavailable")
    write(root, source, "source change\n")
    commit(root)
    assert select(root, base)["mode"] == "full"


def test_non_fast_forward_push_cannot_hide_old_branch_shared_removal(tmp_path):
    root, common = repository(tmp_path)
    git(root, "checkout", "-qb", "old-branch")
    write(root, "core/shared/only_shared.py")
    before = commit(root, "old branch shared source")
    git(root, "checkout", "-qb", "new-branch", common)
    write(root, "docs/new.md", "# New branch\n")
    commit(root, "new branch only documents")
    assert select(root, before)["mode"] == "full"


def test_pr_uses_merge_base_while_validating_current_merged_checkout(tmp_path):
    root, common = repository(tmp_path)
    git(root, "checkout", "-qb", "feature")
    write(root, "frontend/src/features/sales/SalesTable.vue", "PR source change\n")
    head = commit(root, "PR feature")
    git(root, "checkout", "-qb", "base-branch", common)
    write(root, "core/shared/base_only.py", "concurrent base source\n")
    base = commit(root, "concurrent base change")
    git(root, "merge", "--no-ff", "-qm", "synthetic merge", head)
    result = select(root, base, head=head, extra=("--event", "pull_request"))
    assert result["mode"] == "targeted"
    assert covered(root / "frontend", result["frontend_targets"], FRONTEND_FILES) == {
        "src/features/sales/SalesPage.test.ts"
    }
    assert ARCHITECTURE_READER in covered(root, python_paths(result), PYTHON_FILES)
