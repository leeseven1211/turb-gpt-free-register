"""缓存必须和完整扫描发现相同的键，失效时不能放宽测试隔离。"""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path

import pytest

from tools import isolated_env_keys as keys
from tools import test_isolated as runner


@pytest.fixture
def project(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir(mode=0o700)
    monkeypatch.setenv("HOME", str(home))
    root = tmp_path / "repo"
    (root / "core").mkdir(parents=True)
    (root / "core/a.py").write_text('os.getenv("DEMO_KEY", "hidden-default")')
    monkeypatch.setattr(runner, "__file__", str(root / "tools/test_isolated.py"))
    monkeypatch.setenv("DATABASE_URL", "postgresql://local:hidden-pass@127.0.0.1/turb_test")
    return root


def scan(project, mode="use"):
    from tools.local_validation.env_index import scan_keys
    return scan_keys(project, mode)


def cached_file():
    path, = (Path.home() / ".cache/turb-validation").glob("*.json")
    return path


def test_cli_checks_actual_environment_each_time(project, monkeypatch, capsys):
    monkeypatch.setenv("DEMO_KEY", "hidden-value")
    for args in ([], ["--env-index", "compare"], ["--env-index", "use"]):
        assert runner.main([*args, "--dry-run"]) == 0
        out = capsys.readouterr()
        assert json.loads(out.out)["application_env_keys_removed"] == len(keys.collect_application_env_keys(project))
        if not args:
            assert not (Path.home() / ".cache/turb-validation").exists()
        elif "compare" in args:
            assert "一致" in out.err and "不一致" not in out.err
    path = cached_file()
    assert "hidden-" not in path.read_text()
    assert path.stat().st_mode & 0o077 == 0
    assert runner.main(["--env-index", "use", "--schema", "public"]) == 2

    def probe(env):
        assert "DEMO_KEY" not in env
        assert env["UNRELATED_X"] == "fresh"
        raise runner.TestEnvironmentError("停止探库")

    monkeypatch.setenv("UNRELATED_X", "fresh")
    monkeypatch.setattr(runner, "_probe_database", probe)
    assert runner.main(["--env-index", "use"]) == 2
    assert "停止探库" in capsys.readouterr().err


def test_reads_new_deleted_renamed_and_same_timestamp_sources(project):
    source = project / "core/a.py"
    stamp = source.stat()
    assert "DEMO_KEY" in scan(project)
    source.write_text('os.getenv("NEXT_KEY", "hidden-default")')
    os.utime(source, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    added = project / "core/new.py"
    added.write_text('fields = [{"key": "CONFIG_ONLY_KEY"}]')
    result = scan(project)
    assert "NEXT_KEY" in result and not {"DEMO_KEY", "CONFIG_ONLY_KEY"} & result
    (project / "config").mkdir()
    added.rename(project / "config/schema.py")
    source.unlink()
    result = scan(project)
    assert "CONFIG_ONLY_KEY" in result and "NEXT_KEY" not in result
    assert result == keys.collect_application_env_keys(project)


def test_hot_scan_skips_parse_until_version_changes(project, monkeypatch):
    from tools.local_validation import env_index

    expected = scan(project)
    seen = []
    original = keys._extract_keys

    def count(path, text):
        seen.append(path)
        return original(path, text)

    monkeypatch.setattr(keys, "_extract_keys", count)
    assert scan(project) == expected and not seen
    for tag in ("python-changed", "rules-changed"):
        monkeypatch.setattr(env_index, "_version", lambda: tag)
        assert scan(project) == expected
    assert seen == [project / "core/a.py"] * 2


def test_broken_index_recovers_and_broken_source_fails(project):
    expected = scan(project)
    path = cached_file()
    path.write_text(path.read_text().replace("DEMO_KEY", "FAKE_KEY"))
    assert scan(project) == expected
    path.write_text("broken")
    assert scan(project) == expected
    (project / "core/a.py").write_text("if (")
    with pytest.raises(keys.TestEnvironmentError):
        scan(project)


def test_untrusted_cache_and_symlink_are_left_untouched(project):
    expected = scan(project)
    file = cached_file()
    file.chmod(0o644)
    raw = file.read_bytes()
    (project / "web.py").write_text('os.getenv("OTHER_KEY")')
    assert scan(project) == expected | {"OTHER_KEY"}
    assert file.read_bytes() == raw
    backup = file.with_suffix(".old")
    file.rename(backup)
    file.symlink_to(backup)
    assert scan(project) == expected | {"OTHER_KEY"}
    assert file.is_symlink() and backup.read_bytes() == raw


def test_symlinked_cache_directory_is_rejected(project):
    other = project.parent / "other"
    other.mkdir()
    (Path.home() / ".cache").symlink_to(other, target_is_directory=True)
    assert "DEMO_KEY" in scan(project)
    assert not list(other.iterdir())


def test_parallel_use_and_interrupted_publish(project, monkeypatch):
    with ThreadPoolExecutor(4) as pool:
        assert all("DEMO_KEY" in value for value in pool.map(scan, [project] * 8))
    path = cached_file()
    before = path.read_bytes()
    (project / "web.py").write_text('os.getenv("ADDED_KEY")')

    def interrupted(*args, **kwargs):
        raise OSError("写入中断")

    monkeypatch.setattr(os, "replace", interrupted)
    assert "ADDED_KEY" in scan(project)
    assert path.read_bytes() == before


def test_source_changed_while_parsing_is_rescanned(project, monkeypatch):
    original = keys._extract_keys

    def change(path, text):
        if "DEMO_KEY" in text:
            path.write_text('os.getenv("NEWER_KEY")')
        return original(path, text)

    monkeypatch.setattr(keys, "_extract_keys", change)
    actual = scan(project)
    assert "NEWER_KEY" in actual and "DEMO_KEY" not in actual


def test_compare_reports_difference_and_uses_original(project, capsys, monkeypatch):
    from tools.local_validation import env_index

    expected = keys.collect_application_env_keys(project)
    monkeypatch.setattr(env_index, "_indexed", lambda root, reference: {"WRONG_KEY"})
    assert scan(project, "compare") == expected
    assert "不一致" in capsys.readouterr().err


def test_loaded_scanner_rules_invalidate_old_entry(project, monkeypatch):
    source = project / "core/a.py"
    source.write_text('read_new_key("NEW_FIELD")')
    assert "NEW_FIELD" not in scan(project)
    monkeypatch.setattr(keys, "_ENV_HELPERS", keys._ENV_HELPERS | {"read_new_key"})
    assert "NEW_FIELD" in scan(project)


def test_mismatch_must_not_be_reused(project, monkeypatch, capsys):
    from tools.local_validation import env_index

    expected = scan(project)
    path = cached_file()
    data = json.loads(path.read_bytes())
    data["files"]["core/a.py"][1] = []
    data.pop("checksum")
    data["checksum"] = env_index._digest(env_index._encode(data))
    path.write_bytes(env_index._encode(data))
    assert scan(project, "compare") == expected
    assert "不一致" in capsys.readouterr().err
    assert scan(project) == expected


@pytest.mark.parametrize("mode", ["off", "compare", "use"])
def test_invalid_encoding_preserves_original_error(project, mode):
    (project / "web.py").write_bytes(b"\xff")
    with pytest.raises(UnicodeDecodeError):
        scan(project, mode)
