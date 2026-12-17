"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from core.operations import settlement
from core.runtime.context import AdmissionGate
from core.storage.operations import settlements
from tests.operations.test_settlement_coordinator import intent_for
from tests.operations.settlement_deadlines_support import (
    account_tail,
    overdue,
    submit_receipt,
)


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
    def observe_retired_deadline(deadline=None):
        try:
            with operation_deadline(deadline) as deadline:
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

    # 认领有外层总期限，单项期限先退出时外层仍能解释正在进行的 I/O。
    expected_overdue = [False] if initial_transfer else [True, False]
    assert observations == [
        (active, ("settlement", "settlement_scope"), "settlement_storage_unavailable")
        for active in expected_overdue
    ]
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
