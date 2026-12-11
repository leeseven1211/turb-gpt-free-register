"""固定已查证的跨领域消费者，防止按目录选测漏掉调用方。"""

import pytest

from tests.tools.ci_fixtures import PYTHON_FILES, commit, covered, python_paths, repository, select, write


@pytest.mark.parametrize("area,consumers", [
    ("bulk_operations", ("codex", "integrations")),
    ("email", ("config", "auth", "rust", "webui")),
    ("proxy", ("webui",)),
    ("sms", ("runtime",)),
])
def test_backend_domain_includes_verified_consumers(tmp_path, area, consumers):
    root, _ = repository(tmp_path)
    primary = "bulk" if area == "bulk_operations" else area
    for name in (primary, *consumers):
        write(root, f"tests/{name}/test_consumer.py", "def test_consumer():\n    pass\n")
    base = commit(root, "consumer fixtures")
    write(root, f"core/{area}/changed.py")
    commit(root)
    selected = select(root, base)
    assert selected["mode"] == "targeted"
    expected = {f"tests/{name}/test_consumer.py" for name in (primary, *consumers)}
    assert expected <= covered(root, python_paths(selected), PYTHON_FILES | expected)


@pytest.mark.parametrize("area,consumer", [("accounts", "bulk"), ("tasks", "registration")])
def test_frontend_domain_includes_runtime_consumer(tmp_path, area, consumer):
    root, _ = repository(tmp_path)
    for name in (area, consumer):
        write(root, f"frontend/src/features/{name}/Consumer.test.ts", "test('consumer', () => {});\n")
    base = commit(root, "consumer fixtures")
    write(root, f"frontend/src/features/{area}/Changed.vue")
    commit(root)
    selected = select(root, base)
    assert {f"src/features/{name}" for name in (area, consumer)} <= set(selected["frontend_targets"])


@pytest.mark.parametrize("source,consumers", [
    ("accounts/queryAdapter.ts", ("accounts.test.ts", "accounts-import.test.ts")),
    ("teams/contracts.ts", ("teams.test.ts",)),
])
def test_domain_exports_include_api_tests_that_import_them(tmp_path, source, consumers):
    root, _ = repository(tmp_path)
    area = source.split("/")[0]
    write(root, f"frontend/src/features/{area}/Consumer.test.ts", "test('consumer', () => {});\n")
    for name in consumers:
        write(root, f"frontend/src/api/{name}", "test('api', () => {});\n")
    base = commit(root, "api consumer fixtures")
    write(root, f"frontend/src/features/{source}")
    commit(root)
    assert {f"src/api/{name}" for name in consumers} <= set(select(root, base)["frontend_targets"])


@pytest.mark.parametrize("source,consumer", [
    ("frontend/src/features/accounts/queuedActions.ts", "tests/operations/test_account_tasks.py"),
    ("frontend/src/features/config/styles/navigation.css", "tests/webui/test_dashboard_api.py"),
    ("webui/static/task-center/sales.js", "tests/webui/test_page_asset_template.py"),
])
def test_frontend_source_and_bundle_include_python_source_readers(tmp_path, source, consumer):
    root, _ = repository(tmp_path)
    area = "config" if "/config/" in source else "accounts" if "/accounts/" in source else "sales"
    write(root, f"frontend/src/features/{area}/Consumer.test.ts", "test('consumer', () => {});\n")
    write(root, consumer, "def test_source_reader():\n    pass\n")
    base = commit(root, "source reader fixture")
    write(root, source, "source change\n")
    commit(root)
    result = select(root, base)
    assert result["python_enabled"] is True
    assert consumer in covered(root, python_paths(result), {consumer})
