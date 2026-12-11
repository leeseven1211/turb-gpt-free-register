"""发布 CLI 的源码与固定发布目录识别边界。"""
import json
import subprocess

import pytest

from tests.tools.release_fixtures import _git_source, _manifest_only_release_fixture
from tools.release import MANIFEST_NAME, ReleaseError, check_release, main as release_main, prepare_release


@pytest.mark.parametrize(("selector", "damage"), [
    ("--release-dir", "missing"),
    ("--release-dir", "directory"),
    ("--release-dir", "broken_symlink"),
    ("--root", "directory"),
    ("--root", "broken_symlink"),
])
def test_cli_rejects_invalid_release_manifest(tmp_path, capsys, selector, damage):
    source = _git_source(tmp_path)
    if damage == "directory":
        (source / MANIFEST_NAME).mkdir()
    elif damage == "broken_symlink":
        (source / MANIFEST_NAME).symlink_to(source / "absent.json")
    assert release_main(["check", selector, str(source), "--json"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert "缺少 release manifest" in output.err


def test_cli_identifies_source_checkout_and_standalone_release(tmp_path, capsys):
    source = _git_source(tmp_path)
    assert release_main(["check", "--root", str(source), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["source"] == str(source.resolve())
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source, text=True).strip()
    release = prepare_release(source, tmp_path / "releases", "standalone")
    assert not (release / ".git").exists()
    assert release_main(["check", "--release-dir", str(release), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["source_commit"] == revision


@pytest.mark.parametrize("damage", ["missing", "directory", "broken_symlink"])
def test_release_cli_explicit_release_dir_never_downgrades_to_source_check(
    tmp_path, monkeypatch, capsys, damage,
):
    from tools import release as release_tool

    release = _manifest_only_release_fixture(tmp_path / "explicit")
    marker = release / "release-manifest.json"
    marker.unlink()
    if damage == "directory":
        marker.mkdir()
    elif damage == "broken_symlink":
        marker.symlink_to(tmp_path / "absent-manifest.json")
    monkeypatch.setattr(release_tool, "_validate_project_files", lambda _root: {"source_only": 1})
    assert release_tool.main([
        "check", "--release-dir", str(release), "--release-id", "explicit", "--json",
    ]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "release check failed" in captured.err


@pytest.mark.parametrize("damage", ["directory", "broken_symlink"])
def test_release_cli_root_marker_never_downgrades_to_source_check(
    tmp_path, monkeypatch, capsys, damage,
):
    from tools import release as release_tool

    source = tmp_path / "source"
    source.mkdir()
    marker = source / "release-manifest.json"
    if damage == "directory":
        marker.mkdir()
    else:
        marker.symlink_to(tmp_path / "absent-manifest.json")
    monkeypatch.setattr(release_tool, "_validate_project_files", lambda _root: {"source_only": 1})
    assert release_tool.main(["check", "--root", str(source), "--json"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "release check failed" in captured.err


def test_release_cli_unmarked_source_check_remains_available(tmp_path, monkeypatch, capsys):
    from tools import release as release_tool

    source = tmp_path / "source"
    source.mkdir()
    monkeypatch.setattr(release_tool, "_validate_project_files", lambda _root: {"source_only": 1})
    assert release_tool.main(["check", "--root", str(source), "--json"]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report == {"ok": True, "source": str(source.resolve()), "locks": {"source_only": 1}}


def test_release_checker_rejects_unrecorded_nested_manifest_name(tmp_path):
    release = _manifest_only_release_fixture(tmp_path / "nested-extra")
    nested = release / "docs" / "release-manifest.json"
    nested.parent.mkdir()
    nested.write_text('{"unrecorded": true}\n', encoding="utf-8")
    with pytest.raises(ReleaseError, match="文件清单不一致"):
        check_release(release, validate_project=False)


def test_release_checker_hashes_recorded_nested_manifest_name(tmp_path):
    release = _manifest_only_release_fixture(tmp_path / "nested-recorded", nested_manifest=True)
    assert check_release(release, validate_project=False)["files"] == 5
    (release / "docs" / "release-manifest.json").write_text("tampered\n", encoding="utf-8")
    with pytest.raises(ReleaseError, match="文件校验失败"):
        check_release(release, validate_project=False)
