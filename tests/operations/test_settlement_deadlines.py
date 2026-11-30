"""在另一条线程上观察正在执行的结算 I/O，模拟时钟推进无须真实等待。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from functools import partial
from threading import Event
from types import SimpleNamespace

import pytest

from core.operations import settlement
from core.runtime.context import AdmissionGate
from core.storage.operations import settlements
from tests.operations.test_settlement_coordinator import domain_for, execution, intent_for, registry


def overdue():
    with settlement._LOCK:
        return settlement._overdue_operation()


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


@pytest.fixture
def account_tail(registry):
    job = execution("scope")
    job.settlement_domain = domain_for("scope")
    job.claimed_run = {"id": 7, "account_id": 11, "resource_family": "test_family"}
    ticket = {"domain_id": job.settlement_domain.domain_id, "execution_key": "operation_run:7",
              "run_id": 7, "permit_id": job.permit_id, "execution_id": job.execution_id}
    return settlement.register_execution(job, ticket)


def submit_receipt(intent, deadline):
    return {"transition_id": intent.transition_id}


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


@pytest.mark.parametrize("initial_transfer", [False, True])
@pytest.mark.parametrize("failure", ["storage_failure", "late_success"])
def test_scope_failure_is_published_before_its_deadline_is_retired(
        account_tail, monkeypatch, initial_transfer, failure):
    job = account_tail.execution
    gate = AdmissionGate()
    gate.unblock("startup")
    now = [100.0]
    monkeypatch.setattr(settlement, "_ADMISSION", gate)
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: now[0]))
    monkeypatch.setattr(settlements, "account_tail_isolated", lambda *args, **kwargs: True)
    intent = intent_for(job, status="success")
    if not initial_transfer:
        settlement.settle(job, intent, submit_receipt)

    observations = []
    operation_deadline = settlement._operation_deadline

    @contextmanager
    def observe_retired_deadline():
        try:
            with operation_deadline() as deadline:
                yield deadline
        except Exception:
            # 截止时间刚注销、调用者尚未收到异常时，模拟另一条线程更新门禁。
            settlement._update_admission()
            observations.append((overdue(), gate.reasons(), account_tail._scope_error))
            raise

    def read_past_deadline(ticket, *, deadline, **kwargs):
        now[0] = deadline
        settlement.runtime_status()
        assert "settlement" in gate.reasons()
        if failure == "storage_failure":
            raise ConnectionError("模拟账号隔离取证失败")
        return True

    monkeypatch.setattr(settlement, "_operation_deadline", observe_retired_deadline)
    monkeypatch.setattr(settlements, "account_tail_isolated", read_past_deadline)
    if initial_transfer:
        settlement.settle(job, intent, submit_receipt)
        assert account_tail.receipt is not None
    else:
        expected_error = ConnectionError if failure == "storage_failure" else TimeoutError
        with pytest.raises(expected_error):
            settlement.claim_allowed(
                "operation_run:8", [{"kind": "account", "key": "12:test_family", "limit": 1}], conn=None)

    assert observations == [(False, ("settlement", "settlement_scope"), "settlement_storage_unavailable")]
    assert gate.reasons() == ("settlement", "settlement_scope")
    assert not settlement.claim_scope_may_match(
        "operation_run:8", [{"kind": "account", "key": "12:test_family", "limit": 1}])


def test_cleanup_with_heartbeat_key_requires_original_handle(account_tail, monkeypatch):
    job = account_tail.execution
    job._permit_renewal = SimpleNamespace(release=lambda: True, participating=True)
    settlement.register_cleanup(job, job._permit_renewal, key=f"permit_heartbeat:{job.permit_id}")
    monkeypatch.setattr(settlements, "account_tail_isolated",
                        lambda *args, **kwargs: pytest.fail("未知句柄应先在本地拒绝"))
    settlement.settle(job, intent_for(job, status="success"), submit_receipt)
    assert account_tail._account_scope is None
    assert not settlement.claim_allowed("operation_run:8", [{"kind": "account", "key": "12:test_family",
                                                             "limit": 1}], conn=None)


@pytest.mark.parametrize("overlap", ["write_during_read", "read_during_write"])
def test_resource_mutation_prevents_installing_stale_scope(account_tail, monkeypatch, overlap):
    job = account_tail.execution
    intent = intent_for(job, status="success")
    if overlap == "write_during_read":
        def read_snapshot(ticket, **kwargs):
            # 先取得数据库快照，随后另一个资源写入事务在安装证明之前完成。
            with settlement.resource_change(ticket["run_id"], domain=job.settlement_domain):
                pass
            return True

        monkeypatch.setattr(settlements, "account_tail_isolated", read_snapshot)
        settlement.settle(job, intent, submit_receipt)
    else:
        monkeypatch.setattr(settlements, "account_tail_isolated",
                            lambda *args, **kwargs: pytest.fail("资源写入期间应先关闭取证"))
        with settlement.resource_change(job.claimed_run["id"], domain=job.settlement_domain):
            settlement.settle(job, intent, submit_receipt)
            assert account_tail._account_scope is None
    assert account_tail._account_scope is None
    assert not settlement.claim_allowed("operation_run:8", [{"kind": "account", "key": "12:test_family",
                                                             "limit": 1}], conn=None)
