"""发布包中的前端页面源码、锁文件和构建产物。"""
import json
import subprocess

import pytest

from tests.tools.release_fixtures import _commit_fixture_paths, _dashboard_source, _git_source
from tools.release import TASK_CENTER_ENTRYPOINTS, ReleaseError, check_release, prepare_release


def test_release_keeps_dashboard_sources_and_assets_without_frontend_private_files(tmp_path):
    source = _git_source(tmp_path)
    files = _dashboard_source(source)
    private_files = (
        "frontend/node_modules/example/index.js",
        "frontend/.vite/deps/cache.js",
        "frontend/.cache/build.json",
        "frontend/coverage/index.html",
        "frontend/dist/dashboard.js",
        "frontend/test-results/result.json",
        "frontend/playwright-report/index.html",
        "frontend/.npmrc",
        "frontend/.env.local",
        "frontend/vite.config.local.ts",
    )
    for relative in private_files:
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("private fixture\n", encoding="utf-8")
    _commit_fixture_paths(source, [*files, *private_files])

    release = prepare_release(source, tmp_path / "releases", "dashboard")

    assert check_release(release)["ok"] is True
    for relative, content in files.items():
        assert (release / relative).read_text(encoding="utf-8") == content
    for relative in private_files:
        assert not (release / relative).exists()
    manifest = json.loads((release / "release-manifest.json").read_text(encoding="utf-8"))
    lock_entry = next(item for item in manifest["files"] if item["path"] == "frontend/package-lock.json")
    assert manifest["locks"]["frontend/package-lock.json"] == lock_entry["sha256"]


@pytest.mark.parametrize("missing", [
    "frontend/package-lock.json",
    "webui/static/dashboard/dashboard.js",
    "webui/static/dashboard/dashboard.css",
])
def test_prepare_dashboard_rejects_missing_lock_or_built_assets(tmp_path, missing):
    source = _git_source(tmp_path)
    files = _dashboard_source(source, omit=missing)
    _commit_fixture_paths(source, list(files))

    with pytest.raises(ReleaseError, match=missing.replace(".", r"\.")):
        prepare_release(source, tmp_path / "releases", "dashboard")


@pytest.mark.parametrize("page", ["proxy", "emailHistory", "bulk"])
@pytest.mark.parametrize("omitted", ["source", "script", "style"])
def test_prepare_rejects_incomplete_optional_page(tmp_path, page, omitted):
    source = _git_source(tmp_path)
    files = _dashboard_source(source)
    paths = {
        "source": f"frontend/src/{page}.ts",
        "script": f"webui/static/{page}/{page}.js",
        "style": f"webui/static/{page}/{page}.css",
    }
    missing = paths.pop(omitted)
    for relative in paths.values():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        files[relative] = "/* page fixture */\n"
        path.write_text(files[relative], encoding="utf-8")
    _commit_fixture_paths(source, list(files))
    with pytest.raises(ReleaseError, match=missing.replace(".", r"\.")):
        prepare_release(source, tmp_path / "releases", page)


@pytest.mark.parametrize(("page", "template_name"), [
    ("proxy", "webui/templates/index.html"),
    ("emailHistory", "webui/templates/index.html"),
    ("bulk", "webui/templates/index.html"),
])
def test_prepare_rejects_template_pointing_to_absent_bundle(tmp_path, page, template_name):
    source = _git_source(tmp_path)
    files = _dashboard_source(source)
    template = source / template_name
    template.parent.mkdir(parents=True, exist_ok=True)
    template.write_text(f'<div data-module-url="{page}/{page}.js"></div>\n', encoding="utf-8")
    _commit_fixture_paths(source, [*files, template_name])
    with pytest.raises(ReleaseError, match=f"frontend/src/{page}"):
        prepare_release(source, tmp_path / "releases", "missing-page")


@pytest.mark.parametrize("lock_hash", [None, "0" * 64])
def test_check_dashboard_requires_frontend_lock_manifest_hash(tmp_path, lock_hash):
    source = _git_source(tmp_path)
    _commit_fixture_paths(source, list(_dashboard_source(source)))
    release = prepare_release(source, tmp_path / "releases", "dashboard")
    manifest_path = release / "release-manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if lock_hash is None:
        manifest["locks"].pop("frontend/package-lock.json")
    else:
        manifest["locks"]["frontend/package-lock.json"] = lock_hash
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ReleaseError, match="lock|依赖锁"):
        check_release(release)


def test_prepare_release_keeps_frontend_accounts_source_closure(tmp_path):
    """固定 release 需要保留 accounts 页面可重建的 TS/Vue/CSS 源码。"""
    source = _git_source(tmp_path)
    files = {
        "frontend/src/features/accounts/AccountsList.vue": "<style src='./accounts.css' />\n",
        "frontend/src/features/accounts/accounts.css": ".accounts { display: block; }\n",
        "frontend/src/features/accounts/account-actions.ts": "export const action = true;\n",
        "frontend/src/features/accounts/private.json": '{"secret": true}\n',
        "frontend/src/features/accounts/logs/private.ts": "export const privateValue = true;\n",
        "frontend/src/features/accounts/.env": "PRIVATE=1\n",
    }
    for relative, content in files.items():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=source, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=release-test",
            "-c",
            "user.email=release-test@example.invalid",
            "commit",
            "-qm",
            "test: 保留 accounts 页面源码闭包",
        ],
        cwd=source,
        check=True,
    )

    release = prepare_release(source, tmp_path / "releases", "frontend-accounts")

    assert check_release(release)["ok"] is True
    for relative in (
        "frontend/src/features/accounts/AccountsList.vue",
        "frontend/src/features/accounts/accounts.css",
        "frontend/src/features/accounts/account-actions.ts",
    ):
        assert (release / relative).is_file()
    for relative in (
        "frontend/src/features/accounts/private.json",
        "frontend/src/features/accounts/logs/private.ts",
        "frontend/src/features/accounts/.env",
    ):
        assert not (release / relative).exists()


def _console_spa_source(source, *, omit=None):
    manifest = {
        "index.html": {
            "file": "assets/main-deadbeef.js",
            "css": ["assets/main-deadbeef.css"],
            "isEntry": True,
        },
        "src/features/accounts/AccountsPageShell.vue": {
            "file": "assets/accounts-12345678.js",
        },
    }
    files = {
        "frontend/package.json": '{"name": "turb-console", "private": true}\n',
        "frontend/package-lock.json": '{"name": "turb-console", "lockfileVersion": 3, "packages": {}}\n',
        "frontend/index.html": '<!doctype html><script type="module" src="/src/app/main.ts"></script>\n',
        "frontend/src/app/main.ts": "console.log('spa');\n",
        "webui/static/console/manifest.json": json.dumps(manifest) + "\n",
        "webui/static/console/assets/main-deadbeef.js": "console.log('entry');\n",
        "webui/static/console/assets/main-deadbeef.css": "body {}\n",
        "webui/static/console/assets/accounts-12345678.js": "export default {};\n",
    }
    for relative, content in files.items():
        if relative == omit:
            continue
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return [name for name in files if name != omit]


def test_prepare_release_accepts_unified_console_spa_and_manifest_closure(tmp_path):
    source = _git_source(tmp_path)
    files = _console_spa_source(source)
    _commit_fixture_paths(source, files)

    release = prepare_release(source, tmp_path / "releases", "console-spa")
    assert check_release(release)["ok"] is True
    for relative in files:
        assert (release / relative).is_file()


@pytest.mark.parametrize("missing", [
    "frontend/index.html",
    "frontend/src/app/main.ts",
    "webui/static/console/manifest.json",
    "webui/static/console/assets/main-deadbeef.js",
    "webui/static/console/assets/main-deadbeef.css",
    "webui/static/console/assets/accounts-12345678.js",
])
def test_prepare_console_rejects_missing_manifest_or_referenced_chunk(tmp_path, missing):
    source = _git_source(tmp_path)
    files = _console_spa_source(source, omit=missing)
    _commit_fixture_paths(source, files)

    with pytest.raises(ReleaseError, match=missing.replace(".", r"\.")):
        prepare_release(source, tmp_path / "releases", "console-missing")


def test_check_release_accepts_legacy_task_center_release_containing_frontend_index_html(tmp_path):
    """含 legacy task-center 产物与 frontend/index.html 的旧发布包不得被误判为 console SPA。"""
    source = _git_source(tmp_path)
    files = {
        "worker.py": "print('worker')\n",
        "frontend/package.json": '{"name": "turb-console", "private": true}\n',
        "frontend/package-lock.json": '{"name": "turb-console", "lockfileVersion": 3, "packages": {}}\n',
        "frontend/index.html": '<!doctype html><div id="task-center-root"></div>\n',
        "webui/static/task-center/task-center.css": "body {}\n",
    }
    for page in TASK_CENTER_ENTRYPOINTS:
        source_name = "main" if page == "task-center" else page
        files[f"frontend/src/{source_name}.ts"] = f"export const page = '{page}';\n"
        files[f"webui/static/task-center/{page}.js"] = f"console.log('{page}');\n"
    for relative, content in files.items():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _commit_fixture_paths(source, list(files))

    release = prepare_release(source, tmp_path / "releases", "legacy-task-center")
    assert check_release(release)["ok"] is True
