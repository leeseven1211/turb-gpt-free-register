"""运行时发布身份必须来自通过校验的发布清单。"""
import json
import subprocess

import pytest

from core.runtime.bootstrap import RuntimeBootstrap
from tests.tools.release_fixtures import _git_source
from tools.release import prepare_release


def test_runtime_bootstrap_uses_validated_release_manifest_without_git(tmp_path, monkeypatch):
    """离开 Git 的真实 release 只能以已校验 manifest 作为运行身份。"""
    source = _git_source(tmp_path)
    release = prepare_release(source, tmp_path / "releases", "manifest-runtime")
    runtime_dir = tmp_path / "runtime"
    expected_release = subprocess.run(
        ["git", "-C", str(source), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()

    def fail_if_git(*_args, **_kwargs):
        raise AssertionError("固定 release 不应回退调用 Git")

    monkeypatch.setattr("core.runtime.bootstrap.subprocess.run", fail_if_git)
    bootstrap = RuntimeBootstrap.from_environment(
        project_root=release,
        environment={
            "TURB_RUNTIME_MODE": "worker",
            "TURB_INSTANCE_ID": "release-test",
            "TURB_RUNTIME_DIR": str(runtime_dir),
        },
    )

    assert bootstrap.release == expected_release
    assert bootstrap.legacy_paths is False
    assert not runtime_dir.exists()


def test_runtime_bootstrap_fails_closed_on_manifest_without_git_fallback(tmp_path, monkeypatch):
    """损坏的 manifest 不得被祖先 Git 或环境变量伪造身份掩盖。"""
    source = _git_source(tmp_path)
    release = prepare_release(source, tmp_path / "releases", "manifest-broken")
    manifest = release / "release-manifest.json"
    manifest.write_text("{\n  \"source_commit\": \"short\"\n}\n", encoding="utf-8")
    git_called = False

    def fail_if_git(*_args, **_kwargs):
        nonlocal git_called
        git_called = True
        raise AssertionError("损坏的固定 release 不应回退调用 Git")

    monkeypatch.setattr("core.runtime.bootstrap.subprocess.run", fail_if_git)
    with pytest.raises(ValueError, match="runtime_release_manifest_invalid"):
        RuntimeBootstrap.from_environment(
            project_root=release,
            environment={
                "TURB_RUNTIME_MODE": "worker",
                "TURB_RUNTIME_DIR": str(tmp_path / "runtime"),
                "TURB_RELEASE": "a" * 40,
            },
        )
    assert git_called is False


def test_runtime_bootstrap_fails_closed_on_manifest_marker_directory(tmp_path, monkeypatch):
    """manifest 标记路径被占用为目录时也不得退回祖先 Git。"""
    root = tmp_path / "release"
    root.mkdir()
    (root / "release-manifest.json").mkdir()
    git_called = False

    def fail_if_git(*_args, **_kwargs):
        nonlocal git_called
        git_called = True
        raise AssertionError("固定 release 标记异常时不应回退调用 Git")

    monkeypatch.setattr("core.runtime.bootstrap.subprocess.run", fail_if_git)
    with pytest.raises(ValueError, match="runtime_release_manifest_invalid"):
        RuntimeBootstrap.from_environment(
            project_root=root,
            environment={
                "TURB_RUNTIME_MODE": "worker",
                "TURB_RUNTIME_DIR": str(tmp_path / "runtime"),
            },
        )
    assert git_called is False


@pytest.mark.parametrize(
    "damage",
    [
        "bad_json", "wrong_schema", "wrong_release_id", "short_commit",
        "changed_file", "missing_file", "extra_file", "private_file",
        "file_symlink", "broken_manifest_symlink", "wrong_lock",
    ],
)
def test_runtime_bootstrap_rejects_damaged_release_before_git(tmp_path, monkeypatch, damage):
    source = _git_source(tmp_path)
    release = prepare_release(source, tmp_path / "releases", "integrity")
    marker = release / "release-manifest.json"
    if damage in {"wrong_schema", "wrong_release_id", "short_commit", "wrong_lock"}:
        manifest = json.loads(marker.read_text(encoding="utf-8"))
        if damage == "wrong_schema":
            manifest["schema_version"] = 999
        elif damage == "wrong_release_id":
            manifest["release_id"] = "other"
        elif damage == "short_commit":
            manifest["source_commit"] = "a" * 7
        else:
            manifest["locks"]["requirements.txt"] = "a" * 64
        marker.write_text(json.dumps(manifest), encoding="utf-8")
    elif damage == "bad_json":
        marker.write_text("{", encoding="utf-8")
    elif damage == "changed_file":
        (release / "app.py").write_text("changed\n", encoding="utf-8")
    elif damage == "missing_file":
        (release / "app.py").unlink()
    elif damage == "extra_file":
        (release / "extra.py").write_text("EXTRA=True\n", encoding="utf-8")
    elif damage == "private_file":
        (release / ".env").write_text("PRIVATE=synthetic\n", encoding="utf-8")
    elif damage == "file_symlink":
        (release / "app.py").unlink()
        (release / "app.py").symlink_to(source / "app.py")
    elif damage == "broken_manifest_symlink":
        marker.unlink()
        marker.symlink_to(tmp_path / "absent.json")

    def fail_if_git(*_args, **_kwargs):
        raise AssertionError("damaged release must never fall back to Git")

    monkeypatch.setattr("core.runtime.bootstrap.subprocess.run", fail_if_git)
    with pytest.raises(ValueError, match="runtime_release_manifest_invalid"):
        RuntimeBootstrap.from_environment(
            project_root=release,
            environment={"TURB_RUNTIME_MODE": "worker", "TURB_RUNTIME_DIR": str(tmp_path / "runtime")},
        )
    assert not (tmp_path / "runtime").exists()


def test_runtime_bootstrap_accepts_checkout_but_rejects_git_subdirectory(tmp_path):
    source = _git_source(tmp_path)
    bootstrap = RuntimeBootstrap.from_environment(project_root=source, environment={})
    assert len(bootstrap.release) == 40
    nested = source / "nested"
    nested.mkdir()
    with pytest.raises(ValueError, match="runtime_release_unavailable"):
        RuntimeBootstrap.from_environment(project_root=nested, environment={})
