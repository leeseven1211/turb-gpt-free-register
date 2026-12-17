"""提交原执行的结算回执，并核实已发生的终态取代。"""
from __future__ import annotations

from collections.abc import Mapping

from .settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending,
    SettlementIntent,
)


def _submit_once(owner, item):
    try:
        with owner._operation_deadline() as deadline:
            receipt = item._submit(item.intent, deadline)
        if not isinstance(receipt, Mapping):
            raise OperationSettlementPending("settlement_receipt_missing")
        if str(receipt.get("transition_id", "")) != item.intent.transition_id:
            raise OperationSettlementConflict("settlement_receipt_identity_mismatch")
        if receipt.get("request_digest", item.intent.request_digest) != item.intent.request_digest:
            raise OperationSettlementConflict("settlement_receipt_digest_mismatch")
        frozen = owner._freeze(receipt)
    except Exception as exc:
        with owner._CONDITION:
            item.inflight = False
            owner._failure(item, exc)
            owner._update_admission()
            owner._CONDITION.notify_all()
        if isinstance(exc, (OperationSettlementConflict, OperationSettlementFenced)):
            raise
        raise OperationSettlementPending("operation_settlement_pending") from None
    with owner._CONDITION:
        item._receipt = frozen
        item._blocked_error = ""
        item._reconcile_required = False
        item._durable_pending = getattr(item.execution, "settlement_domain", None) is not None
        item.error_code = ""
        item.inflight = False
        item.next_attempt = 0.0
        owner._update_admission()
        owner._CONDITION.notify_all()
    return owner.thaw(frozen)


def settle(owner, execution, intent, submit):
    if not isinstance(intent, SettlementIntent):
        raise TypeError("settle requires a sealed intent")
    retry_resources = False
    durable_retry = None
    # 首次移交前核实账号范围，避免健康请求在每次正常移交时先采到一次全局关闭。
    with owner._LOCK:
        original = owner._find(execution)
        scope = owner._local_account_scope(original, intent) if original and original.intent is None else None
        resource_generation = original._resource_generation if original is not None else None
    scope_error = ""
    if scope is not None:
        try:
            if not owner._scope_in_storage(original, scope):
                scope = None
        except Exception:
            # 隔离证据读取失败时保守阻止其他准入，原任务仍应正常提交回执。
            scope_error = original._scope_error
            scope = None
    with owner._CONDITION:
        item = owner._find(execution)
        if item is None:
            raise OperationSettlementFenced("settlement_responsibility_missing")
        if item.intent is not None and not owner.same_intent(item.intent, intent):
            raise OperationSettlementConflict("settlement_intent_conflict")
        rollback = intent.payload.get("subtype") == "unstarted_rollback"
        if rollback and item._callback_started:
            raise OperationSettlementConflict("settlement_callback_already_started")
        for name in ("permit_id", "execution_id"):
            if str(intent.origin.get(name, "")) != str(item.ticket.get(name, "")):
                raise OperationSettlementFenced("settlement_origin_mismatch")
        if item.inflight:
            raise OperationSettlementPending("operation_settlement_pending")
        if item._receipt is not None:
            if not item._blocked_error:
                return owner.thaw(item._receipt)
            # Explicit repeated same-intent confirmation is the only local
            # rearm boundary; it never invokes a business callback.
            item._blocked_error = ""
            item.error_code = ""
            item.next_attempt = 0.0
            retry_resources = True
            durable_retry = item._blocked_cleanup
        if item._disposition is not None and item._blocked_error in owner._PERMANENT_CODES:
            # Supersession grants resource authority, never a terminal receipt.
            # Explicit same-intent confirmation may retry only that cleanup.
            item._blocked_error = ""
            item.error_code = ""
            item.next_attempt = 0.0
            retry_resources = True
        if item._disposition is not None and not retry_resources:
            raise OperationSettlementFenced("settlement_original_intent_superseded")
        if item.intent is None:
            item.intent, item._submit = intent, submit
            item._account_scope = scope if item._resource_generation == resource_generation else None
            item._scope_error = scope_error or item._scope_error
        if rollback:
            # Winning this lock proves the callback has never started and
            # irrevocably closes its admission, including a cancelled future.
            item.callback_exited = True
        precleanup = owner._precleanup_pending(item)
        if precleanup and item._blocked_error in owner._PERMANENT_CODES:
            item._blocked_error = ""
            item.error_code = ""
            item.next_attempt = 0.0
            retry_resources = True
        if precleanup and not retry_resources:
            item.stage = "resources"
            item.error_code = item._blocked_error or "settlement_cleanup_pending"
            owner._update_admission()
            owner._CONDITION.notify_all()
            raise OperationSettlementPending("operation_settlement_pending")
        if not retry_resources:
            item._blocked_error = ""
            item.inflight = True
            item.stage = "settlement"
            owner._update_admission()
            owner._CONDITION.notify_all()
    if retry_resources:
        if durable_retry is not None:
            try:
                owner.retry_cleanup(domain=execution.settlement_domain, identity=durable_retry)
            except Exception as exc:
                with owner._CONDITION:
                    owner._failure(item, exc)
                    owner._update_admission()
                raise OperationSettlementPending("operation_settlement_pending") from None
            item._blocked_cleanup = None
        owner._progress(item)
        if item._disposition is not None:
            raise OperationSettlementFenced("settlement_original_intent_superseded")
        if item.error_code or item._receipt is None:
            raise OperationSettlementPending("operation_settlement_pending")
        return item.receipt
    return owner._submit_once(item)


def _reconcile_once(owner, item):
    domain = getattr(item.execution, "settlement_domain", None)
    if domain is None:
        raise OperationSettlementFenced("settlement_original_domain_missing")
    owner._run_cleanups(item, before_transition=True)
    owner._run_cleanups(item, before_transition=False)
    from core.storage.operations import settlements
    with owner._operation_deadline() as deadline:
        disposition = settlements.reconcile_superseded(item.intent, domain=domain, deadline=deadline)
    if not isinstance(disposition, Mapping):
        raise OperationSettlementPending("settlement_supersession_unproved")
    if disposition.get("disposition_kind") == "original_receipt":
        receipt = disposition.get("receipt")
        if (not isinstance(receipt, Mapping)
                or receipt.get("transition_id") != item.intent.transition_id
                or receipt.get("request_digest", item.intent.request_digest) != item.intent.request_digest):
            raise OperationSettlementConflict("settlement_receipt_identity_mismatch")
        with owner._LOCK:
            item._receipt = owner._freeze(receipt)
            item._durable_pending = True
    else:
        result = disposition.get("result")
        if (disposition.get("disposition_kind") != "live_superseded"
                or disposition.get("original_intent_committed") is not False
                or not isinstance(result, Mapping)
                or result.get("original_intent_committed") is not False
                or not result.get("event_uuid")
                or disposition.get("transition_id", result.get("transition_id")) != item.intent.transition_id
                or disposition.get("request_digest", result.get("request_digest")) != item.intent.request_digest
                or disposition.get("lease_disposition", result.get("lease_disposition")) != "exact_original_token_absent"
                or result.get("resource_disposition") not in {"no_blocking_resources", "cleanup_pending"}):
            raise OperationSettlementConflict("settlement_supersession_proof_mismatch")
        for key in ("domain_id", "permit_id", "execution_id", "ticket_id", "run_id", "run_uuid"):
            if key in item.intent.origin and str(disposition.get(key, "")) != str(item.intent.origin[key]):
                raise OperationSettlementConflict("settlement_supersession_identity_mismatch")
        with owner._LOCK:
            item._disposition = owner._freeze(disposition)
            item._durable_pending = result["resource_disposition"] != "no_blocking_resources"
    with owner._LOCK:
        item._reconcile_required = False
        item.error_code = ""
        item.next_attempt = 0.0
