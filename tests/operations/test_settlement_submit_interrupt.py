"""原提交线程收到控制信号后仍保留精确结算责任，并允许原意图重试。"""
import pytest

from core.operations import settlement
from tests.operations.settlement_coordinator_support import execution, intent_for, registry


@pytest.mark.parametrize('error', [KeyboardInterrupt, SystemExit])
def test_submit_control_signal_clears_inflight_without_abandoning_original(error, registry):
    context = execution('interrupted-submit')
    ticket = {'permit_id': context.permit_id, 'execution_id': context.execution_id}
    item = settlement.register_execution(context, ticket)
    intent = intent_for(context, status='success')

    def interrupted(frozen, deadline):
        raise error()

    with pytest.raises(error):
        settlement.settle(context, intent, interrupted)
    assert not item.inflight and not item.released and not context.released
    assert item.intent is intent and item._receipt is None
    assert settlement._key(context, item.ticket) in settlement._EXPECTED
    assert not item._reconcile_required
    item.next_attempt = 0
    item._submit = lambda frozen, deadline: {'transition_id': frozen.transition_id}
    settlement._progress(item)
    assert item.receipt['transition_id'] == intent.transition_id
    assert not item.inflight and not item.released
