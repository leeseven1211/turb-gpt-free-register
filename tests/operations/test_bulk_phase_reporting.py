"""批量阶段只依据已保存的完整回执收口，不改变业务调用和结果。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.operations import bulk_mutation_worker as mutation, bulk_terminate_command as terminate, task_gateway
from core.operations.runtime import OperationCancelled


def _context(task_type, events, *, report_error=None):
    def report(**event):
        events.append(event)
        if report_error is not None:
            raise report_error

    return SimpleNamespace(
        run={"task_type": task_type, "source_system": "native_operations", "data": {"command_id": 17}},
        task_id=7, run_id=11, execution_id="fixture-worker", report=report,
        checkpoint=lambda: None,
        defer=lambda **kwargs: {"status": "deferred", **kwargs},
    )


def _command(operation, count=2):
    return {
        "operation": operation, "targets": list(range(1, count + 1)),
        "input_targets": list(range(1, count + 1)), "parameters": {},
        "chunk_size": 1, "request_key_hash": "fixture-key",
    }


def _item(key, status):
    return {"key": key, "status": status, "reason_code": "termination_failed" if status == "failed" else None,
            "reason": "", "data": None}


def _mutation_run(statuses, *, report_error=None, reused=False, registered=True):
    events, calls = [], []
    context = _context(mutation.TASK_TYPE, events, report_error=report_error)
    command = _command("fixture_bulk", len(statuses))

    def callback(chunk, parameters, *, conn):
        calls.append((chunk, parameters, conn))
        return [_item(key, statuses[key - 1]) for key in chunk]

    def execute(command_id, index, *, apply_chunk, parameters, **kwargs):
        chunk = (command["targets"][index],)
        items = [_item(chunk[0], statuses[index])] if reused else apply_chunk(chunk, parameters, conn="fixture-conn")
        return items, reused, "updated"

    saved = []
    handlers = {"fixture_bulk": SimpleNamespace(callback=callback, after_commit=None)} if registered else {}
    with ExitStack() as stack:
        stack.enter_context(patch.dict(mutation._HANDLERS, handlers, clear=True))
        stack.enter_context(patch.object(mutation.commands, "init"))
        stack.enter_context(patch.object(mutation.commands, "get_command", return_value=command))
        stack.enter_context(patch.object(mutation.commands, "execute_chunk", side_effect=execute))
        stack.enter_context(patch.object(mutation.commands, "save_result", side_effect=lambda *args, **kwargs: saved.append(args[1])))
        result = mutation._handle_claimed_bulk_mutation(context)
    return result, events, calls, saved


@pytest.mark.parametrize(("statuses", "business_status", "phase_state"), [
    (["updated", "updated"], "success", "success"),
    (["updated", "failed"], "partial_success", "failed"),
    (["failed", "failed"], "failed", "failed"),
    (["skipped", "skipped"], "success", "success"),
])
def test_mutation_closes_only_complete_batch_with_accurate_failure_counts(statuses, business_status, phase_state):
    result, events, calls, saved = _mutation_run(statuses)
    assert result.status == business_status
    assert [call[0] for call in calls] == [(1,), (2,)]
    assert [item["status"] for item in saved[0]["items"]] == statuses
    assert events[0]["state"] == "running"
    chunks = [event for event in events if event.get("event_type") == "bulk.chunk.completed"]
    assert [event.get("state") for event in chunks] == ["running", "running"]
    assert chunks[1]["detail"]["failed_count"] == int(statuses[1] == "failed")
    assert events[-1]["state"] == phase_state
    assert events[-1]["detail"]["result_status"] == business_status
    assert events[-1]["detail"]["failed_count"] == statuses.count("failed")
    assert events[-1]["detail"]["updated_count"] == statuses.count("updated")


def test_mutation_reused_receipts_report_whole_batch_without_reexecuting_handler():
    result, events, calls, saved = _mutation_run(["updated", "failed"], reused=True)
    assert result.status == "partial_success"
    assert calls == [] and len(saved) == 1
    assert [event["state"] for event in events] == ["running", "failed"]


def test_mutation_missing_handler_reports_failed_phase_without_business_execution():
    result, events, calls, saved = _mutation_run(["updated"], registered=False)
    assert result.status == "failed"
    assert calls == [] and saved == []
    assert events
    assert events[-1]["state"] == "failed"
    assert events[-1]["detail"]["reason_code"] == "bulk_handler_not_registered"


@pytest.mark.parametrize("error", [RuntimeError("诊断写入失败"), ConnectionError("诊断连接失败")])
def test_mutation_diagnostic_failure_keeps_business_result_and_call_count(error):
    result, events, calls, saved = _mutation_run(["updated", "failed"], report_error=error)
    assert result.status == "partial_success"
    assert len(calls) == 2 and len(saved) == 1


@pytest.mark.parametrize("error", [OperationCancelled("取消"), task_gateway.OperationLeaseLost("租约失效")])
def test_mutation_diagnostic_control_exception_propagates(error):
    with pytest.raises(type(error)):
        _mutation_run(["updated"], report_error=error)


def _terminate_run(statuses, *, report_error=None, deferred=False):
    events, calls, saved = [], [], []
    context = _context(terminate.TASK_TYPE, events, report_error=report_error)
    command = _command(terminate.OPERATION, len(statuses))
    targets = [{"task_id": index + 1, "run_id": index + 21, "ordinal": index} for index in range(len(statuses))]

    def apply(target, context, command_id):
        calls.append(target["task_id"])
        if deferred:
            raise ConnectionError("临时存储异常")
        return _item(target["task_id"], statuses[target["ordinal"]])

    def execute(command_id, index, *, apply_chunk, parameters, **kwargs):
        return apply_chunk((index + 1,), parameters, conn="fixture-conn"), False, "updated"

    with ExitStack() as stack:
        stack.enter_context(patch.object(terminate.commands, "get_command", return_value=command))
        stack.enter_context(patch.object(terminate.storage, "receipt_items", return_value={}))
        stack.enter_context(patch.object(terminate.storage, "targets", return_value=targets))
        stack.enter_context(patch.object(terminate.storage, "assert_owner"))
        stack.enter_context(patch.object(terminate, "_apply", side_effect=apply))
        stack.enter_context(patch.object(terminate.commands, "execute_chunk", side_effect=execute))
        stack.enter_context(patch.object(terminate.commands, "save_result", side_effect=lambda *args, **kwargs: saved.append(args[1])))
        result = terminate._handle(context)
    return result, events, calls, saved


@pytest.mark.parametrize(("statuses", "business_status", "phase_state"), [
    (["updated", "updated"], "success", "success"),
    (["updated", "failed"], "partial_success", "failed"),
    (["failed", "failed"], "failed", "failed"),
    (["skipped", "skipped"], "success", "success"),
])
def test_terminate_closes_from_saved_receipts_without_altering_business(statuses, business_status, phase_state):
    result, events, calls, saved = _terminate_run(statuses)
    assert result.status == business_status
    assert calls == [1, 2]
    assert [item["status"] for item in saved[0]["items"]] == statuses
    assert [event["state"] for event in events] == ["running", phase_state]
    assert events[-1]["detail"]["result_status"] == business_status
    assert events[-1]["detail"]["failed_count"] == statuses.count("failed")


def test_terminate_deferred_storage_does_not_claim_batch_finished():
    result, events, calls, saved = _terminate_run(["updated"], deferred=True)
    assert result["status"] == "deferred"
    assert calls == [1] and saved == []
    assert [event["state"] for event in events] == ["running"]


@pytest.mark.parametrize("error", [RuntimeError("诊断写入失败"), ConnectionError("诊断连接失败")])
def test_terminate_diagnostic_failure_keeps_business_result_and_call_count(error):
    result, events, calls, saved = _terminate_run(["updated", "failed"], report_error=error)
    assert result.status == "partial_success"
    assert calls == [1, 2] and len(saved) == 1


@pytest.mark.parametrize("error", [OperationCancelled("取消"), task_gateway.OperationLeaseLost("租约失效")])
def test_terminate_diagnostic_control_exception_propagates(error):
    with pytest.raises(type(error)):
        _terminate_run(["updated"], report_error=error)
