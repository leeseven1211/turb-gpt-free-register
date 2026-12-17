"""正常归还接线保留实际责任，未知应答期间持续冻结新增义务。"""
import pytest

from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementConflict
from tests.operations.settlement_coordinator_support import registry
from tests.operations.test_permit_handoff import handoff


def prepare(handoff):
    context, item, release, clear = handoff
    item._receipt['blocking_count_hint'] = 0
    item._release_inflight = item._handoff_release_inflight = False
    return context, item, release, clear


def test_cleanup_publishes_release_only_after_real_storage_ack(handoff):
    context, item, release, clear = prepare(handoff)
    settlement._progress(item)
    release.assert_called_once()
    assert context.released and item.released and item.stage == 'released'
    assert settlement._key(context, item.ticket) not in settlement._EXPECTED
    assert not item.inflight and not item._release_inflight and not item._handoff_release_inflight
    clear.assert_called_once()


def test_real_blocker_keeps_permit_and_restores_original_cleanup_path(handoff):
    context, item, release, clear = prepare(handoff)
    release.return_value = False
    settlement._progress(item)
    assert not context.released and not item.released and item._durable_pending
    assert 'blocking_count_hint' not in item._receipt
    assert not item._release_inflight and not item._handoff_release_inflight
    clear.assert_not_called()


def test_unknown_ack_stays_frozen_and_exact_retry_can_finish(handoff):
    context, item, release, clear = prepare(handoff)
    release.side_effect = [OSError('模拟提交应答丢失'), True]
    settlement._progress(item)
    assert item._handoff_release_pending and item._handoff_release_inflight
    assert not item.inflight and not item._release_inflight and not item.released
    actor = type('LateActor', (), {'release': lambda self: True})()
    with pytest.raises(OperationSettlementConflict):
        settlement.register_cleanup(context, actor, key='late')
    with pytest.raises(OperationSettlementConflict):
        with settlement.resource_change(context.claimed_run['id'], domain=context.settlement_domain):
            pytest.fail('未知提交期间不能新增资源')
    item.next_attempt = 0
    item._scope_error = 'settlement_storage_unavailable'
    settlement._progress(item)
    assert item.released and context.released
    assert item._scope_error == 'settlement_storage_unavailable'
    assert not item._handoff_release_pending and not item._handoff_release_inflight
    assert release.call_count == 2
    clear.assert_called_once()


@pytest.mark.parametrize('error', [KeyboardInterrupt, SystemExit])
def test_storage_control_signal_preserves_unknown_release_freeze(error, handoff):
    context, item, release, clear = prepare(handoff)
    release.side_effect = error()
    with pytest.raises(error):
        settlement._progress(item)
    assert not item.inflight and not item._release_inflight
    assert item._handoff_release_pending and item._handoff_release_inflight
    assert not context.released and not item.released
    clear.assert_not_called()
