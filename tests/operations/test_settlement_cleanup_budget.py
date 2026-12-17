"""结算连续清理共用单轮期限，收到停机指令不得继续使用旧预算。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import settlement, settlement_cleanup
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements
from tests.operations.settlement_coordinator_support import domain_for, execution, registry


@pytest.mark.parametrize("boundary", ["shutdown", "stop", "expired", "waiting", "blocked", "diagnostic"])
def test_yield_after_first_job_when_budget_or_progress_changes(registry, monkeypatch, boundary):
    domain = domain_for("budget")
    item = SimpleNamespace(execution=execution("budget"))
    now = [100.0]
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def first(**kwargs):
        if boundary == "shutdown":
            settlement.begin_shutdown(now[0] + .1)
        if boundary == "stop":
            settlement.stop_runtime(now[0])
        if boundary == "expired":
            now[0] = kwargs["deadline"]
        if boundary == "waiting":
            return None
        if boundary == "blocked":
            return {"state": "pending", "error_code": "settlement_cleanup_waiting"}
        if boundary == "diagnostic":
            return {"state": "done", "diagnostics": [{"error_code": "settlement_storage_unavailable"}]}
        return {"state": "done"}

    run = Mock(side_effect=first)
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    result = settlement_cleanup._cleanup_receipt(settlement, item, domain, 3)
    run.assert_called_once_with(domain=domain, deadline=100 + settlement._ATTEMPT_SECONDS,
                                permit_id=item.execution.permit_id, execution_id=item.execution.execution_id)
    if boundary == "diagnostic":
        assert result["diagnostics"]
    assert not settlement._OPERATION_DEADLINES


@pytest.mark.parametrize("jobs, expected", [(0, 1), (2, 2), (10, 8)])
def test_successful_jobs_share_one_bounded_round(registry, monkeypatch, jobs, expected):
    item = SimpleNamespace(execution=execution("budget"))
    run = Mock(return_value={"state": "done"})
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    settlement_cleanup._cleanup_receipt(settlement, item, domain_for("budget"), jobs)
    assert run.call_count == expected
    assert len({call.kwargs["deadline"] for call in run.call_args_list}) == 1


@pytest.mark.parametrize("resources", [0, 1, 2, 3])
def test_one_progress_finishes_resources_log_and_dependency_before_releasing_permit(registry, monkeypatch, resources):
    job = execution("complete-receipt")
    job.settlement_domain = domain_for("complete-receipt")
    ticket = {"permit_id": job.permit_id, "execution_id": job.execution_id}
    item = settlement.register_execution(job, ticket)
    item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"}, obligations=[
        {"action_kind": "resource_release", "resource_identity": f"route-{index}"}
        for index in range(resources)
    ])
    item._receipt = {"transition_id": item.intent.transition_id}
    item.callback_exited = item.release_requested = True
    pending = ["resource_release"] * resources + ["run_log", "dependency_ready"]
    completed = []

    def run(**kwargs):
        if not pending:
            return None
        completed.append(pending.pop(0))
        return {"state": "done"}

    def release(execution, reason, deadline):
        assert not pending
        execution.released = True

    monkeypatch.setattr(settlements, "mark_cleanup_handoff", Mock(return_value=True))
    monkeypatch.setattr(settlements, "cleanup_receipt_blocking", Mock(return_value=None))
    monkeypatch.setattr(settlements, "run_cleanup_once", run)
    monkeypatch.setattr(settlements, "cleanup_blocks_permit", lambda *args, **kwargs: bool(pending))
    monkeypatch.setattr(settlement, "_scope_is_proven", lambda item: True)
    monkeypatch.setattr(settlement, "_release_execution", release)
    monkeypatch.setattr(settlement_cleanup.settlement_admission, "refresh_resource_scope", lambda *args: None)

    settlement._progress(item)

    assert completed == ["resource_release"] * resources + ["run_log", "dependency_ready"]
    assert job.released and item.released
    assert not any(settlement.active_counts().values())
