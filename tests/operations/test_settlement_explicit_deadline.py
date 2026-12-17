"""原执行的显式补偿预算只能缩短单次或停机期限。"""
from types import SimpleNamespace

import pytest

from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementPending
from core.storage.operations import settlements
from tests.operations.settlement_coordinator_support import execution, intent_for, registry
from tests.operations.settlement_deadlines_support import account_tail


@pytest.mark.parametrize("requested,shutdown,expected", [(101.0, None, 101.0),
                                                          (200.0, None, 105.0),
                                                          (200.0, 102.0, 102.0)])
def test_initial_scope_and_submit_share_bounded_explicit_deadline(
        account_tail, monkeypatch, requested, shutdown, expected):
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: 100.0))
    monkeypatch.setattr(settlement, "_DEADLINE", shutdown)
    seen = []
    monkeypatch.setattr(settlements, "account_tail_isolated",
                        lambda *args, deadline, **kwargs: seen.append(("scope", deadline)) or True)

    def submit(intent, deadline):
        seen.append(("submit", deadline))
        return {"transition_id": intent.transition_id}

    job = account_tail.execution
    settlement.settle(job, intent_for(job, status="success"), submit, deadline=requested)
    assert seen == [("scope", expected), ("submit", expected)]


def test_expired_explicit_submit_retains_intent_without_invoking_adapter(registry, monkeypatch):
    monkeypatch.setattr(settlement, "time", SimpleNamespace(monotonic=lambda: 100.0))
    job = execution("expired-compensation")
    item = settlement.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    intent = intent_for(job, status="cancelled")
    with pytest.raises(OperationSettlementPending):
        settlement.settle(job, intent, lambda *args: pytest.fail("过期提交不应访问适配器"), deadline=99.0)
    assert item.intent is intent
    assert item._receipt is None and not item.inflight
    assert not settlement._OPERATION_DEADLINES
