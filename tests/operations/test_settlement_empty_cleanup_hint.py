"""空待办提示复用移交快照，最终许可事务和本地资源围栏保持权威。"""
from unittest.mock import Mock

import pytest

from core.operations import settlement, settlement_cleanup
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements
from tests.operations.settlement_coordinator_support import domain_for, execution, registry


_MISSING = object()


@pytest.fixture
def pending(registry, monkeypatch):
    context = execution("empty-cleanup")
    context.settlement_domain = domain_for("empty_cleanup")
    ticket = {"permit_id": context.permit_id, "execution_id": context.execution_id}
    item = settlement.register_execution(context, ticket)
    item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
    item._receipt = {"transition_id": item.intent.transition_id, "blocking_count_hint": 0}
    item.callback_exited = item.release_requested = True
    handoff = Mock(return_value={"blocking_cleanup": False})
    fast, fallback, blocks = Mock(return_value={"state": "done"}), Mock(), Mock(return_value=False)
    release = Mock(side_effect=lambda context, reason, deadline: setattr(context, "released", True))
    monkeypatch.setattr(settlements, "mark_cleanup_handoff", handoff)
    monkeypatch.setattr(settlements, "cleanup_receipt_blocking", fast)
    monkeypatch.setattr(settlement_cleanup, "_cleanup_receipt", fallback)
    monkeypatch.setattr(settlements, "cleanup_blocks_permit", blocks)
    monkeypatch.setattr(settlement, "_release_execution", release)
    monkeypatch.setattr(settlement, "_scope_is_proven", lambda item: True)
    return item, handoff, fast, fallback, blocks, release


def test_strict_empty_terminal_hint_reuses_false_handoff_snapshot_and_requests_release(pending):
    item, handoff, fast, fallback, blocks, release = pending
    settlement._progress(item)
    handoff.assert_called_once()
    assert handoff.call_args.kwargs["check_blocking"] is True
    fast.assert_not_called()
    fallback.assert_not_called()
    blocks.assert_not_called()
    release.assert_called_once()
    assert item.released


@pytest.mark.parametrize("hint", [_MISSING, 1, -1, False, 0., "0", None])
def test_old_or_untrusted_hints_keep_original_cleanup_path(pending, hint):
    item, handoff, fast, fallback, blocks, release = pending
    if hint is _MISSING:
        item._receipt.pop("blocking_count_hint")
    else:
        item._receipt["blocking_count_hint"] = hint
    settlement._progress(item)
    assert "check_blocking" not in handoff.call_args.kwargs
    fast.assert_called_once()
    blocks.assert_called_once()
    assert item.released


def test_defer_receipt_keeps_original_cleanup_path_even_with_zero_hint(pending):
    item, handoff, fast, fallback, blocks, release = pending
    item.intent = seal_intent(kind="defer", origin=item.ticket, payload={"run_id": 7})
    settlement._progress(item)
    assert "check_blocking" not in handoff.call_args.kwargs
    fast.assert_called_once()
    blocks.assert_called_once()


def test_zero_hint_is_removed_when_combined_snapshot_detects_pending_work(pending):
    item, handoff, fast, fallback, blocks, release = pending
    handoff.return_value = {"blocking_cleanup": True}
    blocks.return_value = True
    settlement._progress(item)
    fast.assert_not_called()
    blocks.assert_not_called()
    release.assert_not_called()
    assert not item.released and item._durable_pending
    assert "blocking_count_hint" not in item._receipt
    item.next_attempt = 0
    settlement._progress(item)
    fast.assert_called_once()
    blocks.assert_called_once()
    assert "check_blocking" not in handoff.call_args.kwargs
    release.assert_not_called()


def test_zero_hint_cannot_bypass_unconfirmed_handoff(pending):
    item, handoff, fast, fallback, blocks, release = pending
    handoff.return_value = False
    settlement._progress(item)
    handoff.assert_called_once()
    fast.assert_not_called()
    blocks.assert_not_called()
    release.assert_not_called()
    assert not item.released


def test_zero_hint_cannot_bypass_local_actor_cleanup(pending):
    item, handoff, fast, fallback, blocks, release = pending
    class Actor:
        def release(self, *, deadline):
            return False
    item._cleanups.append(settlement._Cleanup(Actor(), "actor", True, False))
    settlement._progress(item)
    handoff.assert_not_called()
    fast.assert_not_called()
    blocks.assert_not_called()
    release.assert_not_called()
    assert not item.released


def test_zero_hint_keeps_scope_refresh_and_does_not_treat_hint_as_cleanup_proof(pending, monkeypatch):
    item, handoff, fast, fallback, blocks, release = pending
    item.intent = seal_intent(kind="terminal", origin=item.ticket, payload={"status": "success"}, obligations=[
        {"action_kind": "resource_release", "resource_identity": "original-route"}])
    refresh, clear, record = Mock(), Mock(), Mock()
    monkeypatch.setattr(settlement_cleanup.settlement_admission, "refresh_resource_scope", refresh)
    monkeypatch.setattr(settlement, "_clear_scan_diagnostic", clear)
    monkeypatch.setattr(settlement, "_record_cleanup_result", record)
    settlement._progress(item)
    fast.assert_not_called()
    refresh.assert_called_once_with(settlement, item)
    clear.assert_not_called()
    record.assert_not_called()
    blocks.assert_not_called()
    release.assert_called_once()
