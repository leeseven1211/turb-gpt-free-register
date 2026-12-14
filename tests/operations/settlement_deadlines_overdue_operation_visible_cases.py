"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from threading import Event
from types import SimpleNamespace
import pytest
from core.operations import settlement
from core.runtime.context import AdmissionGate
from core.storage.operations import settlements
from tests.operations.test_settlement_coordinator import domain_for, execution, intent_for
from tests.operations.settlement_deadlines_support import (
    account_tail,
    overdue,
    submit_receipt,
)


@pytest.mark.parametrize("stage", ["submit", "cleanup", "permit", "scan"])
def test_overdue_operation_visible_from_another_thread_until_io_returns(registry, monkeypatch, stage):
    now = [100.0]
    entered, resume = Event(), Event()

    def wait_for_io():
        entered.set()
        assert resume.wait(2)

    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    job = execution("deadline")
    record = settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    record.created_at = now[0]
    intent = intent_for(job, status="success")

    def submit(intent, deadline):
        if stage == "submit":
            wait_for_io()
        return {"transition_id": intent.transition_id}

    def release_cleanup():
        wait_for_io()
        return True

    def release_permit(job, reason, deadline):
        wait_for_io()
        job.released = True

    if stage == "cleanup":
        settlement.register_cleanup(job, SimpleNamespace(release=release_cleanup), key="test")
    if stage == "submit":
        action = partial(settlement.settle, job, intent, submit)
    elif stage == "scan":
        settlement._remember_domain(domain_for("deadline"))
        monkeypatch.setattr(settlements, "run_cleanup_once", lambda **kwargs: wait_for_io())
        action = settlement._scan_domains
    else:
        settlement.settle(job, intent, submit)
        settlement.callback_exited(job)
        if stage == "permit":
            settlement.request_release(job)
            monkeypatch.setattr(settlement, "_release_execution", release_permit)
        action = partial(settlement._progress, record)

    now[0] += 300  # 已登记很久的任务仍有自己的单次操作预算。
    with ThreadPoolExecutor(1) as pool:
        result = pool.submit(action)
        try:
            assert entered.wait(2)
            assert not overdue()
            now[0] += settlement._ATTEMPT_SECONDS
            assert overdue()
        finally:
            resume.set()
        result.result(timeout=2)
    assert not overdue()


def test_overlapping_operations_with_same_deadline_retire_independently(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    with settlement._operation_deadline():
        with pytest.raises(OSError), settlement._operation_deadline():
            now[0] += settlement._ATTEMPT_SECONDS
            assert overdue()
            raise OSError("模拟第二个操作失败")
        assert overdue()
    assert not overdue()


@pytest.mark.parametrize("observe", ["status", "reserve", "register"])
def test_stalled_carrier_scan_blocks_new_work_and_recovers(registry, monkeypatch, observe):
    now = [100.0]
    entered, resume = Event(), Event()
    gate = AdmissionGate()
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(settlements, "verify_domain", lambda *args, **kwargs: True)

    def scan(**kwargs):
        entered.set()
        assert resume.wait(2)

    monkeypatch.setattr(settlements, "run_cleanup_once", scan)
    assert settlement.start_runtime(domain=domain_for("stalled_scan"), admission=gate)
    gate.unblock("startup")
    try:
        assert entered.wait(2)
        assert settlement.runtime_status()["healthy"]
        with settlement.reserve_admission() as granted:
            assert granted
        assert gate.is_open()

        now[0] += settlement._ATTEMPT_SECONDS
        if observe == "status":
            status = settlement.runtime_status()
            assert status["error_code"] == "settlement_io_timeout"
            assert not status["healthy"]
        elif observe == "reserve":
            with settlement.reserve_admission() as granted:
                assert not granted
        else:
            job = execution("already_claimed")
            settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
        assert gate.reasons() == ("settlement",)
        gate.block("draining")
    finally:
        resume.set()
    with settlement._CONDITION:
        assert settlement._CONDITION.wait_for(lambda: not settlement._SCAN_INFLIGHT, timeout=2)
    assert gate.reasons() == ("draining",)
    assert settlement.runtime_status()["healthy"]
    gate.unblock("draining")
    with settlement.reserve_admission() as granted:
        assert granted


def test_status_keeps_gate_closed_as_overdue_scan_reports_storage_failure(registry, monkeypatch):
    now = [100.0]
    entered, resume = Event(), Event()
    gate = AdmissionGate()
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(settlements, "verify_domain", lambda *args, **kwargs: True)
    observed = []
    classify = settlement.classify_failure

    def scan(**kwargs):
        entered.set()
        assert resume.wait(2)
        raise ConnectionError("模拟存储中断")

    def classify_scan_failure(exc):
        # 在 I/O 返回且扫描结果尚未登记时，模拟一次状态采样。
        settlement.runtime_status()
        observed.append(gate.reasons())
        return classify(exc)

    monkeypatch.setattr(settlements, "run_cleanup_once", scan)
    monkeypatch.setattr(settlement, "classify_failure", classify_scan_failure)
    assert settlement.start_runtime(domain=domain_for("failed_scan"), admission=gate)
    gate.unblock("startup")
    try:
        assert entered.wait(2)
        now[0] += settlement._ATTEMPT_SECONDS
        assert settlement.runtime_status()["error_code"] == "settlement_io_timeout"
    finally:
        resume.set()
    with settlement._CONDITION:
        assert settlement._CONDITION.wait_for(lambda: not settlement._SCAN_INFLIGHT, timeout=2)
    assert observed == [("settlement",)]
    assert gate.reasons() == ("settlement",)
    assert settlement.runtime_status()["error_code"] == "settlement_storage_unavailable"


def test_exited_callback_with_unrequested_permit_release_still_blocks_unknown_claim(registry):
    job = execution("unrequested")
    record = settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    assert settlement.callback_started(job)
    settlement.settle(job, intent_for(job, status="success"), submit_receipt)
    settlement.callback_exited(job)
    assert settlement.active_counts()["permit_pending"] == 1
    assert not record.release_requested
    assert not settlement.claim_allowed("legacy", [], conn=None)


def test_unknown_nonblocking_cleanup_registered_after_receipt_keeps_claims_closed(registry):
    job = execution("late_cleanup")
    settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    assert settlement.callback_started(job)
    settlement.settle(job, intent_for(job, status="success"), submit_receipt)
    settlement.register_cleanup(job, SimpleNamespace(release=lambda: True), key="外部资源", blocking=False)
    counts = settlement.active_counts()
    assert counts["callback_active"] == 1 and counts["resource_pending"] == 0
    assert not settlement.claim_allowed("legacy", [], conn=None)


def test_scope_evidence_returning_at_deadline_cannot_authorize_claim(account_tail, monkeypatch):
    job = account_tail.execution
    now = [100.0]
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(settlements, "account_tail_isolated", lambda *args, **kwargs: True)
    settlement.settle(job, intent_for(job, status="success"), submit_receipt)

    def read_at_deadline(ticket, *, deadline, **kwargs):
        now[0] = deadline
        assert overdue()
        return True

    monkeypatch.setattr(settlements, "account_tail_isolated", read_at_deadline)
    scopes = [{"kind": "account", "key": "12:test_family", "limit": 1}]
    with pytest.raises(TimeoutError):
        settlement.claim_allowed("operation_run:8", scopes, conn=None)
    assert not overdue()
    assert not settlement.claim_scope_may_match("operation_run:8", scopes)
