"""Sentinel 维护服务的离线替身和真实结算回归。"""
import hashlib
import json
import subprocess
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from core.auth.protocol.sentinel_assets import SentinelAssetManager
from tests.auth import sentinel_maintenance_support as maintenance_support
from tests.auth.sentinel_maintenance_support import (
    SDK, VERSION, URL, LOADER, Opener, Response, WorkerConsumer, service,
    isolated_maintenance_database, _wait_until_check_finishes,
)
from tests.storage_support import sentinel_maintenance_facts as sentinel_facts


def test_acceptance_does_not_wait_for_asset_download_lock_or_start_a_worker(tmp_path):
    import fcntl

    cache = tmp_path / "cache"
    cache.mkdir()
    maintenance = service(cache)
    maintenance.manager.timeout_seconds = 0.4
    with (cache / ".lock").open("wb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        before = time.monotonic()
        result = maintenance.start_check()
        assert time.monotonic() - before < 0.25
    assert result["status"] == "queued"
    assert result["running"] is True
    assert not (cache / ".maintenance.lock").exists()
    assert not maintenance_support.workers()


def test_default_download_process_timeout_reaps_hung_child_preserves_candidate_and_allows_retry(tmp_path, monkeypatch):
    import fcntl
    from core.maintenance import sentinel

    cache = tmp_path / "run" / "sentinel-candidates"
    previous = SentinelAssetManager(cache, opener=Opener([LOADER, SDK])).check(refresh=True).artifact
    path = tmp_path / "builtin.js"
    path.write_bytes(SDK)
    parent_entered, parent_release = threading.Event(), threading.Event()

    class HungResolver(Opener):
        def open(self, request, timeout):
            # Reproduce a DNS resolver that does not honor urllib's timeout.
            parent_entered.set()
            parent_release.wait(3)
            raise OSError("private resolver failure")

    real_popen = subprocess.Popen
    children = []
    child_started = cache / "child-started"
    hang_script = (
        "import fcntl,time\n"
        f"handle=open({str(cache / '.lock')!r}, 'a+b')\n"
        "fcntl.flock(handle, fcntl.LOCK_EX)\n"
        f"open({str(child_started)!r}, 'w').write('started')\n"
        "time.sleep(60)\n"
    )
    repo = Path(__file__).resolve().parents[2]
    success_script = (
        "import sys,json\n"
        f"sys.path.insert(0, {str(repo)!r})\n"
        "from tests.auth.test_sentinel_maintenance import SentinelAssetManager,Opener,LOADER,SDK\n"
        f"result=SentinelAssetManager({str(cache)!r}, opener=Opener([LOADER,SDK])).check(refresh=True)\n"
        "print(json.dumps(result.to_dict()))\n"
    )

    def offline_popen(command, **kwargs):
        if len(command) < 2 or not str(command[1]).endswith("check_sentinel_assets.py"):
            return real_popen(command, **kwargs)
        script = hang_script if not children else success_script
        child = real_popen([sys.executable, "-c", script], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(sentinel, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(sentinel, "_PROCESS_TIMEOUT_SECONDS", 0.5)
    monkeypatch.setattr(sentinel, "SentinelAssetManager", lambda cache: SentinelAssetManager(cache, opener=HungResolver(), timeout_seconds=0.1))
    monkeypatch.setattr(subprocess, "Popen", offline_popen)
    maintenance = sentinel.SentinelMaintenanceService(builtin_path=path, builtin_version=VERSION)
    try:
        before = time.monotonic()
        assert maintenance.start_check()["started"] is True
        assert time.monotonic() - before < 0.25
        assert not children
        WorkerConsumer(maintenance).start()
        result = _wait_until_check_finishes(maintenance, timeout=1.5)
        assert result["running"] is False
        assert result["last_status"] == "failed"
        assert result["error_code"] == "download_timeout"
        assert result["candidate"]["sha256"] == previous.sha256
        assert children[0].poll() is not None
        assert child_started.exists()
        assert not parent_entered.is_set()
        with (cache / ".lock").open("rb") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        restored = sentinel.SentinelMaintenanceService(builtin_path=path, builtin_version=VERSION).status()
        assert restored["error_code"] == "download_timeout"
        # 首轮短期限只验证挂死进程会被杀死并回收。正常重试会重新启动 Python
        # 和测试依赖，不要求其在同一 0.5 秒内完成；保持独立的有界等待。
        monkeypatch.setattr(sentinel, "_PROCESS_TIMEOUT_SECONDS", 5)
        assert maintenance.start_check()["started"] is True
        WorkerConsumer(maintenance).start()
        retried = _wait_until_check_finishes(maintenance, timeout=7)
        assert retried["last_status"] == "refreshed"
        assert retried["error_code"] is None
        assert retried["candidate"]["sha256"] == previous.sha256
        assert len(children) == 2 and all(child.poll() is not None for child in children)
    finally:
        parent_release.set()
        for child in children:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=2)


@pytest.mark.parametrize(("payload", "expected"), [
    ({"status": "refreshed", "artifact": {"version": "private-version", "path": "/private/path"}}, "corrupt_cache"),
    ({"status": "failed", "reason": "private-remote-error"}, "check_failed"),
])
def test_default_process_does_not_trust_child_artifact_metadata_or_raw_error(tmp_path, monkeypatch, payload, expected):
    from core.maintenance import sentinel

    real_popen = subprocess.Popen
    children = []

    def offline_popen(command, **kwargs):
        if len(command) < 2 or not str(command[1]).endswith("check_sentinel_assets.py"):
            return real_popen(command, **kwargs)
        script = f"print({json.dumps(payload)!r})"
        child = real_popen([sys.executable, "-c", script], **kwargs)
        children.append(child)
        return child

    monkeypatch.setattr(sentinel, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(sentinel, "SentinelAssetManager", lambda cache: SentinelAssetManager(cache, opener=Opener()))
    monkeypatch.setattr(subprocess, "Popen", offline_popen)
    builtin = tmp_path / "builtin.js"
    builtin.write_bytes(SDK)
    maintenance = sentinel.SentinelMaintenanceService(builtin_path=builtin, builtin_version=VERSION)
    maintenance.start_check()
    assert not children
    WorkerConsumer(maintenance).start()
    result = _wait_until_check_finishes(maintenance)
    assert result["last_status"] == "failed"
    assert result["error_code"] == expected
    assert result["candidate"] is None
    assert "private-" not in json.dumps(result) and "/private/path" not in json.dumps(result)
    assert len(children) == 1 and children[0].poll() is not None


def test_default_process_is_killed_and_reaped_when_reading_its_output_fails(tmp_path, monkeypatch):
    from core.maintenance import sentinel

    real_popen = subprocess.Popen
    children = []

    def broken_pipe_popen(command, **kwargs):
        if len(command) < 2 or not str(command[1]).endswith("check_sentinel_assets.py"):
            return real_popen(command, **kwargs)
        child = real_popen([sys.executable, "-c", "import time;time.sleep(0.5)"], **kwargs)
        communicate = child.communicate
        attempts = []

        def read_output(*args, **kwargs):
            if not attempts:
                attempts.append(True)
                raise OSError("private-pipe-failure")
            return communicate(*args, **kwargs)

        child.communicate = read_output
        children.append(child)
        return child

    monkeypatch.setattr(sentinel, "_PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(sentinel, "SentinelAssetManager", lambda cache: SentinelAssetManager(cache, opener=Opener()))
    monkeypatch.setattr(subprocess, "Popen", broken_pipe_popen)
    builtin = tmp_path / "builtin.js"
    builtin.write_bytes(SDK)
    maintenance = sentinel.SentinelMaintenanceService(builtin_path=builtin, builtin_version=VERSION)
    worker = WorkerConsumer(maintenance)
    refresh = maintenance._refresh_subprocess
    refresh_durations = []

    def timed_refresh():
        before = time.monotonic()
        try:
            return refresh()
        finally:
            refresh_durations.append(time.monotonic() - before)

    monkeypatch.setattr(maintenance, "_refresh_subprocess", timed_refresh)
    maintenance.start_check()
    assert not children
    worker.finish(wait_for_release=False)
    # 快速失败约束覆盖真实子进程的启动、读失败、杀死及回收；
    # Worker 的数据库准入、事件和结算不属于输出管道清理耗时。
    assert len(refresh_durations) == 1 and refresh_durations[0] < 0.25
    worker.wait_for_release()
    assert len(children) == 1 and children[0].poll() < 0
    result = maintenance.status()
    assert result["running"] is False and result["error_code"] == "check_failed"
    assert "private-pipe-failure" not in json.dumps(result)
