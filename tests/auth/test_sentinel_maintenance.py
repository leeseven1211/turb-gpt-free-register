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


def test_missing_cache_status_reads_only_local_builtin_without_creating_cache(tmp_path):
    cache = tmp_path / "candidates"
    summary = service(cache).status()
    assert summary == {
        "ok": True, "running": False, "last_checked_at": None, "last_status": "never",
        "error_code": None, "builtin": {"version": VERSION, "sha256": hashlib.sha256(SDK).hexdigest()},
        "candidate": None, "comparison": "not_checked",
    }
    assert not cache.exists()


def test_double_click_accepts_one_durable_run_and_worker_publishes_safe_metadata(tmp_path):
    worker = WorkerConsumer()
    maintenance = service(tmp_path / "cache", replies=[LOADER, SDK], worker=worker)
    accepted = maintenance.start_check()
    duplicate = maintenance.start_check()
    assert accepted["started"] is True and accepted["running"] is True
    assert duplicate["started"] is False and duplicate["running"] is True
    assert accepted["run_id"] == duplicate["run_id"]
    assert accepted["task_id"] == duplicate["task_id"]
    assert not (tmp_path / "cache").exists()
    assert maintenance.manager.opener.replies == [LOADER, SDK]
    worker.finish()
    result = maintenance.status()
    assert result["running"] is False
    assert result["last_status"] == "refreshed"
    assert result["last_checked_at"] == 1700000000.0
    assert result["comparison"] == "same"
    assert result["candidate"] == {
        "version": VERSION, "sha256": hashlib.sha256(SDK).hexdigest(),
        "fetched_at": result["candidate"]["fetched_at"],
        "generic_status": "static_markers_present", "proto2_status": "static_markers_present",
        "runtime_verified": False,
    }
    assert not worker.failures
    serialized = json.dumps(result)
    assert str(tmp_path) not in serialized and "sdk_url" not in serialized and "loader_sha256" not in serialized


@pytest.mark.parametrize(("version", "builtin", "expected"), [
    ("different", SDK, "version_changed"),
    (VERSION, SDK + b"// different", "content_changed"),
])
def test_candidate_comparison_distinguishes_version_and_content_changes(tmp_path, version, builtin, expected):
    worker = WorkerConsumer()
    maintenance = service(tmp_path / "cache", replies=[LOADER, SDK], worker=worker, builtin=builtin, version=version)
    maintenance.start_check()
    worker.finish()
    assert maintenance.status()["comparison"] == expected


def test_failed_refresh_keeps_candidate_and_persists_failure_across_service_restart(tmp_path):
    worker = WorkerConsumer()
    cache = tmp_path / "cache"
    maintenance = service(cache, replies=[LOADER, SDK, OSError("private-token https://secret.test")], worker=worker)
    maintenance.start_check()
    worker.finish()
    good = maintenance.status()["candidate"]
    accepted = maintenance.start_check()
    worker.finish()
    from core.storage.operations import store

    task = store.get_task(accepted["task_id"], include_events=False)
    assert task["diagnostic_state"] == "ready"
    primary = task["diagnostic"]["primary"]
    assert primary["reason_code"] == "fetch_or_cache_failed"
    assert primary["location"]["step_id"] == "sentinel_check"
    restored = service(cache).status()
    assert restored["last_status"] == "failed"
    assert restored["last_checked_at"] == 1700000000.0
    assert restored["error_code"] == "fetch_or_cache_failed"
    assert restored["candidate"] == good
    assert "private-token" not in json.dumps(restored)


def test_success_metadata_and_time_are_restored_without_network(tmp_path):
    worker = WorkerConsumer()
    cache = tmp_path / "cache"
    maintenance = service(cache, replies=[LOADER, SDK], worker=worker)
    maintenance.start_check()
    worker.finish()
    assert service(cache).status()["last_status"] == "refreshed"
    assert service(cache).status()["comparison"] == "same"


def test_get_status_never_waits_for_a_refresh_holding_the_asset_cache_lock(tmp_path):
    started, release = threading.Event(), threading.Event()
    cache = tmp_path / "cache"
    maintenance = service(cache)

    class BlockingOpener(Opener):
        def open(self, request, timeout):
            started.set()
            assert release.wait(3)
            return super().open(request, timeout)

    maintenance.manager.opener = BlockingOpener([LOADER, SDK])

    worker = WorkerConsumer(maintenance)
    maintenance.start_check()
    thread = worker.start()
    assert started.wait(1)
    try:
        before = time.monotonic()
        result = maintenance.status()
        assert time.monotonic() - before < 0.25
        assert result["running"] is True
        assert maintenance._lease(create=False) is None
        assert not release.is_set()
    finally:
        release.set()
        thread.join(timeout=3)
        assert not thread.is_alive() and not worker.failures
    assert maintenance.status()["last_status"] == "refreshed"
    lease = maintenance._lease(create=False)
    assert lease is not None
    lease.close()


def test_idle_reader_also_does_not_wait_for_an_external_manager_lock(tmp_path):
    import fcntl

    cache = tmp_path / "cache"
    cache.mkdir()
    maintenance = service(cache)
    with (cache / ".lock").open("wb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        before = time.monotonic()
        assert maintenance.status()["last_status"] == "never"
        assert time.monotonic() - before < 0.25


def test_corrupt_metadata_and_raw_failure_are_not_returned(tmp_path):
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / ".lock").touch()
    (cache / "index.json").write_text('{"schema": 1, "latest": "../../secret"}')
    (cache / "last_check.json").write_text(json.dumps({
        "status": "secret-status", "reason": "private-token/secret", "checked_at": 1700000000,
    }))
    result = service(cache).status()
    assert result["candidate"] is None
    assert result["error_code"] == "corrupt_cache"
    assert result["last_status"] == "corrupt"
    assert "private-token" not in json.dumps(result)


def test_worker_handler_recovers_after_unexpected_failure(tmp_path):
    from core.maintenance.sentinel import SentinelMaintenanceService

    cache = tmp_path / "cache"
    entered, release, completed = threading.Event(), threading.Event(), threading.Event()
    worker_daemon = []

    class BrokenManager(SentinelAssetManager):
        def check(self, *, refresh=False):
            worker_daemon.append(threading.current_thread().daemon)
            entered.set()
            assert release.wait(3)
            completed.set()
            raise RuntimeError("private-token")

    builtin = tmp_path / "builtin.js"
    builtin.write_bytes(SDK)
    maintenance = SentinelMaintenanceService(manager=BrokenManager(cache), builtin_path=builtin, builtin_version=VERSION)
    assert maintenance.start_check()["started"] is True
    assert not entered.is_set(), "Web acceptance cannot execute the manager"
    worker = WorkerConsumer(maintenance)
    thread = worker.start()
    assert entered.wait(1)
    assert maintenance.start_check()["started"] is False
    release.set()
    assert completed.wait(1)
    thread.join(timeout=3)
    assert not thread.is_alive() and not worker.failures
    # The terminal status comes from actual gateway settlement.
    for _ in range(100):
        result = maintenance.status()
        if not result["running"]:
            break
        threading.Event().wait(0.005)
    assert result["last_status"] == "failed"
    assert result["error_code"] == "check_failed"
    assert worker_daemon == [True]
    assert "private-token" not in json.dumps(result)


def test_shared_worker_submit_failure_keeps_original_durable_run_queued(tmp_path):
    from core.operations import concurrency, task_gateway
    from core.storage.operations import store

    maintenance = service(tmp_path / "cache", replies=[LOADER, SDK])
    receipt = maintenance.start_check()
    original = sentinel_facts.operation_run(receipt["run_id"])
    assert receipt["started"] is True and receipt["status"] == "queued"
    assert not maintenance.manager.cache_dir.exists()
    admission = sentinel_facts.admit_check(original)
    assert admission.admitted
    # The dispatcher uses this exact rollback if its shared executor rejects a
    # submission; it must release the unused permit and keep the same identity.
    sentinel_facts.rollback_check(admission.context)
    maintenance_support.current_owner().native.wait_for_execution_released(admission.context)
    queued = sentinel_facts.operation_run(receipt["run_id"])
    assert queued["status"] == "queued"
    assert queued["id"] == original["id"] and queued["task_id"] == original["task_id"]
    assert queued["data"]["last_requeue_reason"] == "executor_submit_failed"
    assert admission.context.released
    assert not concurrency.has_active_execution(admission.context.execution_key)
    repeated = maintenance.start_check()
    assert repeated["started"] is False and repeated["run_id"] == receipt["run_id"]
    WorkerConsumer(maintenance).finish()
    assert maintenance.status()["last_status"] == "refreshed"


def test_separate_service_instances_share_a_nonblocking_check_lease(tmp_path):
    worker = WorkerConsumer()
    cache = tmp_path / "cache"
    first = service(cache, replies=[LOADER, SDK], worker=worker)
    second = service(cache)
    receipt = first.start_check()
    repeated = second.start_check()
    assert receipt["started"] is True and repeated["started"] is False
    assert receipt["run_id"] == repeated["run_id"]
    assert second.status()["running"] is True
    assert not cache.exists(), "queued Web requests must not acquire a file lease"
    worker.finish()
    assert second.status()["running"] is False
    assert second.status()["last_status"] == "refreshed"


from tests.auth.sentinel_maintenance_cases1 import (
    test_acceptance_does_not_wait_for_asset_download_lock_or_start_a_worker,
    test_default_download_process_timeout_reaps_hung_child_preserves_candidate_and_allows_retry,
    test_default_process_does_not_trust_child_artifact_metadata_or_raw_error,
    test_default_process_is_killed_and_reaped_when_reading_its_output_fails,
)
