"""正常终态在精确本地冻结下，将移交和许可归还交给原存储事务。"""
from collections.abc import Mapping
from types import SimpleNamespace

from .execution_context import ExecutionContext
from .settlement_contracts import SettlementDomain, SettlementIntent, _digest


def _same_ticket(left, right):
    if not isinstance(left, Mapping) or not isinstance(right, Mapping):
        return False
    try:
        return _digest(left) == _digest(right)
    except (TypeError, ValueError):
        return False


def _normal_receipt(item, context):
    ticket, domain = context.settlement_ticket, context.settlement_domain
    intent, receipt, run = item.intent, item._receipt, context.claimed_run
    if (not _same_ticket(ticket, item.ticket) or type(domain) is not SettlementDomain
            or domain.database_url != context._domain_url or domain.permit_schema != context.domain_schema
            or not isinstance(run, Mapping) or not isinstance(receipt, Mapping) or type(intent) is not SettlementIntent
            or intent.kind != "terminal" or intent.payload.get("status") != "success"
            or receipt.get("transition_id") != intent.transition_id
            or receipt.get("request_digest") != intent.request_digest
            or receipt.get("transition_kind") != "terminal" or receipt.get("status") != "success"
            or type(receipt.get("receipt_id")) is not int or receipt["receipt_id"] <= 0
            or type(ticket.get("version")) is not int or ticket["version"] != 1
            or any(type(ticket.get(key)) is not int or ticket[key] <= 0 for key in ("run_id", "task_id"))
            or run.get("source_system") != "native_operations" or context.task_type != "plan_check"
            or run.get("task_type") != "plan_check" or run.get("resource_family") != "openai_interactive"
            or not isinstance(run.get("data"), Mapping) or not run["data"].get("bulk_target_round_id")
            or intent.origin.get("lease_requirement") != "final" or not intent.origin.get("lease_token")):
        return False
    expected = {
        "permit_id": context.permit_id, "execution_id": context.execution_id,
        "execution_key": context.execution_key, "domain_id": domain.domain_id,
        "operation_schema": domain.operation_schema, "permit_schema": domain.permit_schema,
        "run_id": run.get("id"), "run_uuid": run.get("run_uuid"),
        "task_id": run.get("task_id"), "task_uuid": run.get("task_uuid"),
    }
    if any(not value or ticket.get(key) != value or intent.origin.get(key) != value
           for key, value in expected.items()):
        return False
    return any(kind == "final" and vars(lease).get("token") == intent.origin["lease_token"]
               for lease, kind in item._leases)


def actors_ready(context):
    """只忽略持久待办预读；原责任、回调及所有本地演员仍须精确冻结。"""
    if type(context) is not ExecutionContext:
        return False
    from . import settlement

    with settlement._LOCK:
        item = settlement._find(context)
        return bool(item is not None and item.execution is context and not item.released and not context.released
            and item._release_inflight and getattr(item, "_handoff_release_inflight", False) and not item.inflight
            and item.release_requested and item.callback_exited and not item.callback_active
            and not (item.error_code or item._blocked_error or item._reconcile_required
                     or (item._scope_error and not item._handoff_release_pending)
                     or item._disposition is not None or item._resource_mutations)
            and _normal_receipt(item, context)
            and all(settlement._lease_confirmed(lease) for lease, _ in item._leases)
            and all(not cleanup.blocking or settlement._cleanup_confirmed(cleanup) for cleanup in item._cleanups))


def _same_receipt(local, receipt):
    if not isinstance(local, Mapping) or not isinstance(receipt, Mapping):
        return False
    identifier = receipt.get("id", receipt.get("receipt_id"))
    if (type(identifier) is not int or identifier <= 0 or type(local.get("receipt_id")) is not int
            or local["receipt_id"] != identifier
            or ("id" in receipt and "receipt_id" in receipt and receipt["receipt_id"] != identifier)):
        return False
    return all(isinstance(receipt.get(key), str) and receipt[key] and local.get(key) == receipt[key]
        for key in ("receipt_uuid", "transition_id", "request_digest", "actual_digest"))


def actors_ready_for_ticket(ticket, *, receipt=None):
    """存储只获得精确冻结是否成立，不取得上下文或可执行能力。"""
    if not isinstance(ticket, Mapping):
        return False
    from . import settlement

    identity = SimpleNamespace(permit_id=ticket.get("permit_id", ""), execution_id=ticket.get("execution_id", ""),
                               settlement_domain=SimpleNamespace(domain_id=ticket.get("domain_id", "")))
    with settlement._LOCK:
        item = settlement._find(identity)
        return bool(item is not None and _same_ticket(item.ticket, ticket)
            and (receipt is None or _same_receipt(item._receipt, receipt)) and actors_ready(item.execution))


def release_locked(owner, context, *, reason, deadline):
    """调用方持有 context 释放锁；数据库确认前保留所有责任与持久待办。"""
    from . import settlement

    context._permit_release_error_code = ""
    with settlement._LOCK:
        item = settlement._find(context)
        if item is None:
            item = getattr(context, "_settlement_responsibility", None)
        original = item is not None and item.execution is context

    def pending(value=None):
        with settlement._LOCK:
            if not original:
                return False
            if value is not None:
                item._handoff_release_pending = value
            return item._handoff_release_pending

    def not_ready():
        if pending():
            context._permit_release_error_code = "settlement_permit_unconfirmed"
        return False

    if not actors_ready(context):
        return not_ready()
    renewal = getattr(context, "_permit_renewal", None)
    try:
        if renewal is not None and not renewal.release(deadline=deadline):
            return not_ready()
    except Exception as exc:
        context._permit_release_error_code, _permanent = settlement.classify_failure(exc)
        return False
    if not actors_ready(context):
        return not_ready()
    try:
        from .handoff_batch_types import HandoffOutcome, NativeHandoffRequest
        from .permit_handoff_batch import _submit

        with settlement._LOCK:
            from . import handoff_batch_runtime
            handoff_batch_runtime.prepare_submission(settlement)
            fingerprint = {key: item._receipt.get(key) for key in
                           ("receipt_id", "receipt_uuid", "transition_id", "request_digest", "actual_digest")}
            effective = settlement._attempt_deadline() if deadline is None else min(
                float(deadline), settlement._attempt_deadline())
        request = NativeHandoffRequest(context.settlement_domain, context.settlement_ticket,
                                       fingerprint, reason, effective)
        outcome = _submit(request)
        if (type(outcome) is not HandoffOutcome or outcome.request_id != request.request_id
                or outcome.permit_id != context.permit_id or outcome.execution_id != context.execution_id
                or outcome.state not in {"released", "active", "not_started", "unknown"}):
            raise RuntimeError("原执行归还缺少完整且精确的结果")
    except BaseException as exc:
        pending(True)
        if not isinstance(exc, Exception):
            context._permit_release_error_code = "settlement_permit_unconfirmed"
            raise
        context._permit_release_error_code, _permanent = settlement.classify_failure(exc)
        return False
    if outcome.state == "not_started":
        return not_ready()
    if outcome.state == "unknown":
        pending(True)
        context._permit_release_error_code = outcome.error_code or "settlement_permit_unconfirmed"
        return False
    pending(False)
    if outcome.state == "released":
        context.released = True
        context._stop.set()
        owner.permits.clear_execution_exit(context.permit_id, context.execution_id)
    return outcome.state == "released"
