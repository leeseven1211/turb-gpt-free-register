"""发布清单、Python 版本、源码边界和原子切换。"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.tools.release_fixtures import _commit_fixture_paths, _git_source
from tools.release import (
    MANIFEST_NAME,
    ReleaseError,
    check_release,
    prepare_release,
    rollback_release,
    switch_release,
)


@pytest.mark.parametrize("python_requires", [">=3.10", ">=3.11"])
def test_release_records_project_python_requirement(tmp_path, python_requires):
    """项目提高 Python 下界后仍可发布，且 manifest 记录真实要求。"""
    source = _git_source(tmp_path)
    (source / "pyproject.toml").write_text(
        f'[project]\nname = "release-fixture"\nrequires-python = "{python_requires}"\n',
        encoding="utf-8",
    )
    _commit_fixture_paths(source, ["pyproject.toml"])

    release = prepare_release(source, tmp_path / "releases", "python-version")
    manifest = json.loads((release / MANIFEST_NAME).read_text(encoding="utf-8"))
    assert manifest["python_requires"] == python_requires
    assert check_release(release)["ok"] is True


@pytest.mark.parametrize("validate_project", [True, False])
@pytest.mark.parametrize("manifest_requires", [">=3.10", ">=3.9", None])
def test_release_rejects_manifest_python_requirement_mismatch(
    tmp_path, manifest_requires, validate_project,
):
    """禁用依赖锁校验也不能允许 manifest 低报项目的 Python 下界。"""
    source = _git_source(tmp_path)
    (source / "pyproject.toml").write_text(
        '[project]\nname = "release-fixture"\nrequires-python = ">=3.11"\n',
        encoding="utf-8",
    )
    _commit_fixture_paths(source, ["pyproject.toml"])
    release = prepare_release(source, tmp_path / "releases", "python-version")
    marker = release / MANIFEST_NAME
    manifest = json.loads(marker.read_text(encoding="utf-8"))
    manifest["python_requires"] = manifest_requires
    marker.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(ReleaseError, match="python_requires"):
        check_release(release, validate_project=validate_project)


@pytest.mark.parametrize("project_text", [
    '[project]\nrequires-python = ">=3.9"\n',
    '[project]\nname = "release-fixture"\n[tool.fixture]\nrequires-python = ">=3.10"\n',
])
def test_release_requires_supported_python_from_project_table(tmp_path, project_text):
    """低于受支持下界或仅在其他表声明要求的项目必须拒绝发布。"""
    source = _git_source(tmp_path)
    (source / "pyproject.toml").write_text(project_text, encoding="utf-8")
    _commit_fixture_paths(source, ["pyproject.toml"])

    with pytest.raises(ReleaseError, match="Python"):
        prepare_release(source, tmp_path / "releases", "unsupported-python")


def test_prepare_manifest_and_atomic_switch_are_recoverable(tmp_path):
    source = _git_source(tmp_path)
    releases = tmp_path / "releases"
    first = prepare_release(source, releases, "r1")
    second = prepare_release(source, releases, "r2")

    report = check_release(first, expected_release_id="r1")
    assert report["ok"] is True
    assert (first / ".env.example").is_file()
    assert not (first / ".env").exists()
    assert not (first / "logs").exists()
    assert (first / "release-manifest.json").is_file()

    current = tmp_path / "current"
    state = tmp_path / "state.json"
    switched = switch_release(releases, "r1", current_link=current, state_file=state)
    assert switched["previous_release"] is None
    assert current.resolve() == first.resolve()
    switch_release(releases, "r2", current_link=current, state_file=state)
    assert current.resolve() == second.resolve()
    rolled_back = rollback_release(releases, current_link=current, state_file=state)
    assert rolled_back["release_id"] == "r1"
    assert current.resolve() == first.resolve()

    (first / "app.py").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ReleaseError):
        check_release(first, expected_release_id="r1")


def test_release_keeps_account_modules_without_copying_private_account_data(tmp_path):
    """发布包须能导入账号领域，同时排除同名数据目录及嵌套私有文件。"""
    source = _git_source(tmp_path)
    files = {
        "core/__init__.py": "",
        "core/accounts/__init__.py": "",
        "core/accounts/search.py": "REGISTRATION_DRIVERS = ('roxy',)\n",
        "core/storage/__init__.py": "",
        "core/storage/accounts/__init__.py": "",
        "core/storage/accounts/data.py": "VALUE = 1\n",
        "tests/accounts/test_search.py": "def test_search(): pass\n",
        "tests/accounts/test_search.cjs": "console.log('ok');\n",
        "webui/static/js/pages/accounts/page.js": "const value = 1;\n",
        "frontend/src/features/accounts/AccountsList.vue": "<style src='./accounts.css' />\n",
        "frontend/src/features/accounts/accounts.css": ".accounts { display: block; }\n",
        "frontend/src/features/accounts/actions.ts": "export const action = true;\n",
        "frontend/src/features/accounts/private.json": '{"private": true}\n',
        "frontend/src/features/accounts/logs/private.ts": "export const value = 'private';\n",
        "accounts/private.py": "PRIVATE = True\n",
        "core/accounts/private.json": '{"private": true}\n',
        "core/storage/accounts/private.json": '{"private": true}\n',
        "core/accounts/logs/private.py": "PRIVATE = True\n",
        "core/accounts/.env": "PRIVATE_TOKEN=test-only\n",
        "core/accounts/__pycache__/private.py": "PRIVATE = True\n",
    }
    for relative, content in files.items():
        path = source / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=source, check=True)
    subprocess.run(
        ["git", "-c", "user.name=release-test", "-c", "user.email=release-test@example.invalid",
         "commit", "-qm", "test: 添加账号源码与私有文件样本"],
        cwd=source, check=True,
    )
    release = prepare_release(source, tmp_path / "releases", "account-modules")
    assert check_release(release)["ok"] is True
    assert (release / "tests/accounts/test_search.py").is_file()
    assert (release / "tests/accounts/test_search.cjs").is_file()
    assert (release / "webui/static/js/pages/accounts/page.js").is_file()
    for name in ("AccountsList.vue", "accounts.css", "actions.ts"):
        assert (release / "frontend/src/features/accounts" / name).is_file()
    for relative in files:
        if "private" in relative or relative.endswith(".env"):
            assert not (release / relative).exists()
    result = subprocess.run(
        [sys.executable, "-c",
         "from core.accounts.search import REGISTRATION_DRIVERS; "
         "from core.storage.accounts.data import VALUE; "
         "assert REGISTRATION_DRIVERS == ('roxy',) and VALUE == 1"],
        cwd=release, capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("recorded", [False, True])
def test_check_nested_manifest_like_any_other_file(tmp_path, recorded):
    source = _git_source(tmp_path)
    relative = Path("docs") / MANIFEST_NAME
    if recorded:
        (source / relative).parent.mkdir()
        (source / relative).write_text("{}\n", encoding="utf-8")
        _commit_fixture_paths(source, [relative.as_posix()])
    release = prepare_release(source, tmp_path / "releases", "nested")
    assert check_release(release)["ok"] is True
    (release / relative).parent.mkdir(exist_ok=True)
    (release / relative).write_text("[]\n", encoding="utf-8")
    with pytest.raises(ReleaseError, match="文件校验失败" if recorded else "文件清单不一致"):
        check_release(release)


def test_check_pre_dashboard_release_verifies_original_package(tmp_path):
    revision = "59795268e2226015fd97b6f76bbbfc09ed6805b0"
    repo = Path(__file__).resolve().parents[2]
    if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", f"{revision}^{{commit}}"],
                      capture_output=True).returncode:
        pytest.skip("历史发布集成用例需要本地 Git 对象")
    source = tmp_path / "old-source"
    subprocess.run(["git", "clone", "--quiet", "--shared", "--no-checkout", str(repo), str(source)], check=True)
    subprocess.run(["git", "-C", str(source), "checkout", "--quiet", "--detach", revision], check=True)
    releases = tmp_path / "releases"
    subprocess.run(
        [sys.executable, "-I", "-B", str(source / "tools/release.py"), "prepare",
         "--source", str(source), "--releases-dir", str(releases), "--release-id", "original"],
        check=True, capture_output=True, text=True,
    )
    release = releases / "original"
    assert check_release(release)["source_commit"] == revision
    with pytest.raises(ReleaseError, match="依赖锁"):
        check_release(release, allow_archived_layout=False)

    # A self-consistent replacement file must still be rejected.
    manifest_path = release / MANIFEST_NAME
    manifest = json.loads(manifest_path.read_text())
    changed = b"replacement\n"
    (release / "README.md").write_bytes(changed)
    readme = next(item for item in manifest["files"] if item["path"] == "README.md")
    readme.update(size=len(changed), sha256=hashlib.sha256(changed).hexdigest())
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ReleaseError):
        check_release(release)
