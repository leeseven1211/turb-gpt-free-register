"""Sentinel 维护诊断遵循进度、检查点与租约顺序。"""

from types import SimpleNamespace

import pytest

from core.maintenance import sentinel


@pytest.mark.parametrize(("mode", "expected_status", "expected_trace", "expected_reason", "operation"), [
    ("config", "failed", [("preflight", "running"), ("preflight", "failed")],
     "maintenance_cache_changed", "sentinel_maintenance_preflight"),
    ("busy", "deferred", [("preflight", "running"), "checkpoint", "lease", "maintenance_cache_busy"], None, None),
    ("paused", "deferred", ["runtime_execution_paused"], None, None),
    ("download", "failed", [("preflight", "running"), "checkpoint", "lease", "checkpoint", ("preflight", "success"),
                            ("sentinel_check", "running"), "run", "close", ("sentinel_check", "failed")],
     "download_timeout", "sentinel_resource_download"),
    ("shape", "failed", [("preflight", "running"), "checkpoint", "lease", "checkpoint", ("preflight", "success"),
                         ("sentinel_check", "running"), "run", "close", ("sentinel_check", "failed")],
     "sdk_marker_missing", "sentinel_resource_validate"),
    ("cache_save", "success", [("preflight", "running"), "checkpoint", "lease", "checkpoint", ("preflight", "success"),
                               ("sentinel_check", "running"), "run", "close", ("sentinel_check", "success")],
     "cache_io_failed", "sentinel_cache_write"),
])
def test_sentinel_keeps_checkpoint_report_and_lease_order(mode, expected_status, expected_trace,
                                                        expected_reason, operation, monkeypatch):
    from contextlib import nullcontext

    trace = []
    reason = {"download": "download_timeout", "shape": "sdk_marker_missing", "cache_save": "cache_io_failed"}.get(mode)

    def acquire(*, create):
        assert create is True
        trace.append("lease")
        return None if mode == "busy" else SimpleNamespace(close=lambda: trace.append("close"))

    def run(lease):
        trace.append("run")
        lease.close()
        return sentinel.AssetCheck("failed", reason) if mode in {"download", "shape"} else sentinel.AssetCheck("refreshed")

    service = SimpleNamespace(_mutex=nullcontext(), _lease=acquire, _run_check=run,
                              _summary=lambda *, running: {"error_code": reason})
    monkeypatch.setattr(sentinel, "_cache_key", lambda current: "different" if mode == "config" else "original")
    monkeypatch.setattr(sentinel, "_execution_allowed", lambda: mode != "paused")
    monkeypatch.setattr(sentinel, "get_service", lambda: service)
    context = SimpleNamespace(
        run={"data": {"cache_key": "original"}}, run_id=7, task_id=3,
        report=lambda *, stage, state, message: trace.append((stage, state)),
        checkpoint=lambda: trace.append("checkpoint"),
        defer=lambda *, delay_seconds, reason: trace.append(reason) or SimpleNamespace(status="deferred"),
    )

    result = sentinel._handle_check(context)

    assert trace == expected_trace
    assert result.status == expected_status
    if expected_reason:
        problem = result.diagnostic["issues"][0] if mode == "cache_save" else result.diagnostic["primary"]
        assert problem["reason_code"] == expected_reason
        assert problem["location"]["operation"] == operation
    else:
        assert getattr(result, "diagnostic", None) is None
