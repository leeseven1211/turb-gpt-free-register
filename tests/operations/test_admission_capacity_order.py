"""容量和公平已拒绝时不遍历收尾账号，实际认领仍保留前后两次核验。"""
from contextlib import nullcontext
from unittest.mock import Mock

import pytest

from core.operations import concurrency_admission, permit_lifecycle, settlement
from core.storage.operations import admission_work, permits


@pytest.fixture
def admission(monkeypatch):
    scopes = [{"kind": "global", "key": "deployment", "limit": 50}]
    monkeypatch.setattr(permit_lifecycle, "admission_in_progress", lambda: nullcontext())
    monkeypatch.setattr(permit_lifecycle, "admission_registration_failed", lambda: False)
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: True)
    monkeypatch.setattr(permits, "current_owner", lambda: {"pid": 1})
    monkeypatch.setattr(concurrency_admission.storage_policy, "participates_settlement", lambda *args: False)
    monkeypatch.setattr(concurrency_admission, "_scope_policy", lambda *args, **kwargs: lambda conn: (scopes, 1, []))
    return scopes


def attempt(claim):
    return concurrency_admission.try_admit_and_claim(
        execution_key="operation_run:7", task_type="plan_check", execution_id="execution-order", claim=claim,
    )


@pytest.mark.parametrize("reason", ["global_capacity", "type_capacity", "batch_capacity", "fairness_turn"])
def test_capacity_or_fairness_denial_skips_tail_proofs(admission, monkeypatch, reason):
    proof = Mock(return_value=True)
    claim = Mock(return_value={"id": 7})
    monkeypatch.setattr(settlement, "claim_allowed", proof)

    def denied(**kwargs):
        assert kwargs["policy"](object()) == (admission, 1, [])
        return {"blocked_by": [reason]}

    monkeypatch.setattr(admission_work, "try_admit", denied)
    result = attempt(claim)
    assert result.blocked_by == (reason,)
    claim.assert_not_called()
    proof.assert_not_called()


def test_real_claim_preserves_before_and_after_proofs(admission, monkeypatch):
    calls = []
    claim = Mock(side_effect=lambda *args: calls.append("claim") or {"id": 7})
    proof = Mock(side_effect=lambda *args, **kwargs: calls.append("after" if "claimed" in kwargs else "before") or True)
    monkeypatch.setattr(settlement, "claim_allowed", proof)

    def admitted(**kwargs):
        conn = object()
        assert kwargs["policy"](conn) == (admission, 1, [])
        assert kwargs["claim"](conn, kwargs["execution_id"]) == {"id": 7}
        return {"blocked_by": []}

    monkeypatch.setattr(admission_work, "try_admit", admitted)
    attempt(claim)
    assert calls == ["before", "claim", "after"]
    assert proof.call_count == 2


@pytest.mark.parametrize("allowed", [(False,), (True, False)])
def test_failed_proof_keeps_account_busy_and_rolls_back_claim(admission, monkeypatch, allowed):
    proof = Mock(side_effect=allowed)
    claim = Mock(return_value={"id": 7})
    monkeypatch.setattr(settlement, "claim_allowed", proof)

    def rejected(**kwargs):
        conn = object()
        assert kwargs["policy"](conn) == (admission, 1, [])
        try:
            kwargs["claim"](conn, kwargs["execution_id"])
        except permits.ClaimUnavailable as error:
            return {"blocked_by": [error.code]}
        pytest.fail("证明失败必须进入原保存点回滚路径")

    monkeypatch.setattr(admission_work, "try_admit", rejected)
    assert attempt(claim).blocked_by == ("account_busy",)
    assert claim.call_count == len(allowed) - 1
