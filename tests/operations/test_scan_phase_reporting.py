"""扫描任务按真实函数边界报告预检和修复观察，远端使用内存替身。"""
from contextlib import ExitStack, nullcontext
from threading import RLock
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.integrations.sub2api import monitor
from core.maintenance import sentinel


def test_sentinel_preflight_has_start_before_existing_confirmed_result():
    events, trace = [], []
    service = SimpleNamespace(_mutex=RLock(), _lease=lambda **_: SimpleNamespace(close=lambda: None),
        _run_check=lambda lease: trace.append("check") or SimpleNamespace(status="cached", reason=None),
        _summary=lambda **_: {})
    context = SimpleNamespace(run={"data": {"cache_key": "fixture"}}, run_id=1, task_id=2,
        report=lambda **event: events.append(event), checkpoint=lambda: None)
    with patch.object(sentinel, "_execution_allowed", return_value=True), patch.object(
        sentinel, "get_service", return_value=service
    ), patch.object(sentinel, "_cache_key", return_value="fixture"), patch(
        "core.runtime.process.get_runtime_context", return_value=None
    ):
        result = sentinel._handle_check(context)
    assert result.status == "success" and trace == ["check"]
    assert [(event["stage"], event["state"]) for event in events] == [
        ("preflight", "running"), ("preflight", "success"),
        ("sentinel_check", "running"), ("sentinel_check", "success"),
    ]


@pytest.mark.parametrize("repair_failed", [False, True])
def test_sub2api_repairs_report_actual_collection_round_result(repair_failed):
    events, trace = [], []
    context = SimpleNamespace(run={"data": {}}, report=lambda **event: events.append(event), checkpoint=lambda: None)

    class Scan:
        def __init__(self, *args):
            self.states, self.changed, self.oauth, self.sync = {}, {}, [], []

        def flush(self, *args, **kwargs):
            trace.append("flush")
            if repair_failed:
                raise RuntimeError("模拟集合提交失败")

    def remote(**kwargs):
        trace.append("remote")
        return []

    with ExitStack() as stack:
        for owner, name, value in (
            (monitor, "_enabled", True), (monitor.client, "configured_monitor_group_ids", [3]),
            (monitor.client, "configured_backend_identity", "fixture"), (monitor.collection_store, "initialize", None),
            (monitor.jobs, "register_handler", None), (monitor.collection_store, "enqueue_due_many", {}),
            (monitor.task_gateway, "notify_dispatch", None), (monitor.repair_store, "list_repairs", []),
            (monitor.collection_store, "accounts", []), (monitor.collection_store, "snapshot", {}),
        ):
            stack.enter_context(patch.object(owner, name, return_value=value))
        stack.enter_context(patch.object(monitor.client, "list_configured_error_accounts", side_effect=remote))
        stack.enter_context(patch.object(monitor.collection_store, "repair_locks", side_effect=lambda *args: nullcontext(set())))
        stack.enter_context(patch.object(monitor.monitor_collections, "Scan", Scan))
        result = monitor._handle_scan(context)
    assert result.status == "success"
    assert trace == ["remote", "flush"]
    states = lambda stage: [event.get("state") for event in events if event.get("stage") == stage]
    assert states("preflight") == ["running", "success"]
    assert states("sub2api_repair") == ["running", "failed" if repair_failed else "success"]


@pytest.mark.parametrize("error_type", [monitor.task_gateway.OperationCancelled, monitor.task_gateway.OperationLeaseLost])
def test_sub2api_empty_continuation_diagnostic_keeps_control_exception_outside_storage_handler(error_type):
    def report(**event):
        if event.get("stage") == "sub2api_repair" and event.get("state") == "skipped":
            raise error_type("取消或租约控制异常")

    context = SimpleNamespace(run={"data": {"continuation_only": True}}, report=report, checkpoint=lambda: None)
    with ExitStack() as stack:
        for owner, name, value in (
            (monitor, "_enabled", True), (monitor.client, "configured_monitor_group_ids", [3]),
            (monitor.client, "configured_backend_identity", "fixture"), (monitor.collection_store, "initialize", None),
            (monitor.jobs, "register_handler", None), (monitor.collection_store, "enqueue_due_many", {}),
            (monitor.task_gateway, "notify_dispatch", None), (monitor, "_continuation_repairs", []),
        ):
            stack.enter_context(patch.object(owner, name, return_value=value))
        with pytest.raises(error_type):
            monitor._handle_scan(context)
