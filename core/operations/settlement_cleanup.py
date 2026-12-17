"""依照原执行的回执和资源证据完成移交、清理与许可归还。"""
from __future__ import annotations

from collections.abc import Mapping

from . import settlement_admission
from .settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending,
)


def cleanup_handoff_ready(owner, ticket):
    """Prove local ownership transfer for this exact persisted obligation."""
    if not isinstance(ticket, Mapping):
        return False
    identity = owner.SimpleNamespace(permit_id=ticket.get("permit_id", ""),
                               execution_id=ticket.get("execution_id", ""),
                               settlement_domain=owner.SimpleNamespace(domain_id=ticket.get("domain_id", "")))
    with owner._LOCK:
        item = owner._find(identity)
        if item is None or not owner._has_authority(item) or not item.callback_exited or item.callback_active:
            return False
        if ticket.get("ticket_id") and ticket.get("ticket_id") != item.ticket.get("ticket_id"):
            return False
        return (all(owner._lease_confirmed(lease) for lease, _ in item._leases)
                and all(not cleanup.blocking or owner._cleanup_confirmed(cleanup) for cleanup in item._cleanups))


def superseded_handoff_ready(owner, origin):
    """Prove actors stopped while leaving final-token authority to storage."""
    if not isinstance(origin, Mapping):
        return False
    identity = owner.SimpleNamespace(
        permit_id=origin.get("permit_id", ""), execution_id=origin.get("execution_id", ""),
        settlement_domain=owner.SimpleNamespace(domain_id=origin.get("domain_id", "")))
    with owner._LOCK:
        item = owner._find(identity)
        if item is None or item.intent is None or not item.callback_exited or item.callback_active:
            return False
        if origin.get("ticket_id") != item.ticket.get("ticket_id"):
            return False
        for key in ("run_uuid", "run_id", "task_id", "domain_id"):
            if key in item.intent.origin and origin.get(key) != item.intent.origin[key]:
                return False
        if origin.get("transition_id", item.intent.transition_id) != item.intent.transition_id:
            return False
        if origin.get("request_digest", item.intent.request_digest) != item.intent.request_digest:
            return False
        return all(not cleanup.blocking or owner._cleanup_confirmed(cleanup) for cleanup in item._cleanups)


def _run_cleanups(owner, item, *, before_transition):
    if (before_transition and item.intent is not None
            and item.intent.origin.get("lease_requirement") == "step_release_unconfirmed"):
        for lease, kind in item._leases:
            if kind != "step" or owner._lease_confirmed(lease):
                continue
            owner._call_cleanup(lease.release)
            if not owner._lease_confirmed(lease):
                raise OperationSettlementPending("settlement_step_scope_unconfirmed")
    for cleanup in item._cleanups:
        if cleanup.before_transition != before_transition or owner._cleanup_confirmed(cleanup):
            continue
        result = owner._call_cleanup(cleanup.handle.release)
        if not owner._confirmed(cleanup.handle, result):
            raise OperationSettlementPending("settlement_cleanup_unconfirmed")
        with owner._LOCK:
            cleanup.confirmed = True


def release_eligible(owner, execution):
    with owner._LOCK:
        item = owner._find(execution)
        return bool(item is not None and item.callback_exited and not item.callback_active
                    and owner._has_authority(item) and not item.inflight
                    and not item.error_code and not owner._resources_pending(item))


def request_release(owner, execution, *, reason="worker_exit"):
    with owner._CONDITION:
        item = owner._find(execution)
        if item is None:
            return False
        item.release_requested = True
        item.reason = str(reason)
        owner._update_admission()
        owner._CONDITION.notify_all()
        return item.released


def _call_cleanup(owner, method, receipt=None):
    parameters = owner.inspect.signature(method).parameters
    keywords = any(item.kind == owner.inspect.Parameter.VAR_KEYWORD for item in parameters.values())
    with owner._operation_deadline() as deadline:
        kwargs = {"deadline": deadline} if "deadline" in parameters or keywords else {}
        if receipt is not None and ("receipt" in parameters or keywords):
            kwargs["receipt"] = receipt
        return method(**kwargs)


def _join_lease(owner, lease):
    heartbeat = vars(lease).get("_heartbeat_thread")
    if heartbeat is not None and heartbeat is not owner.threading.current_thread():
        with owner._operation_deadline() as deadline:
            heartbeat.join(max(0.0, deadline - owner.time.monotonic()))


def _cleanup_receipt(owner, item, domain, releases):
    """同一张回执最多连续推进四项，遇到等待、失败或截止时间立即交还调度。"""
    from core.storage.operations import settlements

    with owner._operation_deadline() as deadline:
        for _ in range(max(1, min(4, releases))):
            result = settlements.run_cleanup_once(
                domain=domain, deadline=deadline, permit_id=item.execution.permit_id,
                execution_id=item.execution.execution_id)
            if (not result or result.get("state") not in {"done", "superseded"}
                    or owner._cleanup_failure_result(result)):
                break
            # 排空可能在上一个动作中发布更短的预算，交还协调器重新核算期限。
            with owner._LOCK:
                if owner._STOP or owner._attempt_deadline() < deadline or owner.time.monotonic() >= deadline:
                    break
    return result


def _progress(owner, item):
    with owner._CONDITION:
        if item.released or item.inflight or item.next_attempt > owner.time.monotonic():
            return
        if item._blocked_error:
            return
        if item._reconcile_required:
            if not item.callback_exited or item.callback_active:
                return
            item.inflight = True
            action = "reconcile"
        elif owner._precleanup_pending(item):
            if not item.callback_exited or item.callback_active:
                return
            item.inflight = True
            action = "precleanup"
        elif item.intent is not None and not owner._has_authority(item):
            item.inflight = True
            action = "submit"
        elif owner._has_authority(item) and item.callback_exited and not item.callback_active:
            item.inflight = True
            action = "cleanup"
        else:
            return
    if action == "submit":
        try:
            owner._submit_once(item)
        except (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced):
            pass
        return
    try:
        if action == "reconcile":
            owner._reconcile_once(item)
            return
        if action == "precleanup":
            owner._run_cleanups(item, before_transition=True)
            with owner._CONDITION:
                item.error_code = ""
                item.stage = "settlement"
                item.next_attempt = 0.0
            return
        # Callback exit transfers handle ownership before the carrier touches
        # lease heartbeat or pending step release.
        for lease, kind in item._leases:
            if owner._lease_confirmed(lease):
                continue
            if kind == "final":
                method_name = "mark_release_confirmed" if item._receipt is not None else "mark_disposition_confirmed"
                method = getattr(lease, method_name, None)
                if method is None:
                    raise OperationSettlementPending("settlement_final_scope_unconfirmed")
                if item._receipt is not None:
                    owner._call_cleanup(method, receipt=item.receipt)
                else:
                    with owner._operation_deadline():
                        method(item.disposition)
            else:
                result = owner._call_cleanup(lease.release)
            owner._join_lease(lease)
            if not owner._lease_confirmed(lease):
                raise OperationSettlementPending("settlement_scope_unconfirmed")
        owner._run_cleanups(item, before_transition=False)
        domain = getattr(item.execution, "settlement_domain", None)
        if domain is not None:
            made_progress = False
            from core.storage.operations import settlements
            if (item._disposition is not None
                    and owner.thaw(item._disposition).get("result", {}).get("resource_disposition") == "cleanup_pending"):
                # A superseded disposition may have been created while an
                # original resource was still reconciliation_required.
                # Readback is pure and lets storage append the exact resource
                # confirmation after its own lock/CAS proof.
                with owner._operation_deadline() as deadline:
                    refreshed = settlements.reconcile_superseded(item.intent, domain=domain, deadline=deadline)
                if isinstance(refreshed, Mapping) and refreshed.get("disposition_kind") == "live_superseded":
                    with owner._LOCK:
                        item._disposition = owner._freeze(refreshed)
            proven = False
            if item._receipt is not None:
                if not getattr(item, "_handoff_confirmed", False):
                    with owner._operation_deadline() as deadline:
                        handoff = settlements.mark_cleanup_handoff(item.ticket, domain=domain, deadline=deadline)
                    if not handoff:
                        raise OperationSettlementPending("settlement_cleanup_handoff_unconfirmed")
                    with owner._LOCK:
                        item._handoff_confirmed = True
                with owner._LOCK:
                    proven = owner._scope_is_proven(item)
                releases = sum(job.get("action_kind") == "resource_release" for job in item.intent.obligations)
                job_budget = releases + 2 if (releases and proven and item.intent.kind == "terminal") else releases
                cleanup_outcome = _cleanup_receipt(owner, item, domain, job_budget)
                with owner._LOCK:
                    cleanup_result = owner._cleanup_failure_result(cleanup_outcome)
                    if (owner._record_cleanup_result(domain, cleanup_result, scoped=True)
                            and cleanup_result.get("blocks_permit", True)):
                        item._durable_pending = True
                        item.error_code = cleanup_result.get("error_code") or "settlement_storage_unavailable"
                        item._blocked_error = item.error_code if cleanup_result.get("blocked") else ""
                        item._blocked_cleanup = (owner._freeze(cleanup_result["identity"])
                                                 if item._blocked_error and cleanup_result.get("identity") else None)
                        item.attempts += 1
                        item.next_attempt = owner.time.monotonic() + float(cleanup_result.get("retry_after_seconds") or .2)
                        return
                    if cleanup_result is None:
                        detail = owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {})
                        identity = detail.get("identity") or {}
                        if (not detail.get("requires_domain_scan")
                                and owner._SCAN_BLOCKED.get(domain.domain_id) not in owner._PERMANENT_CODES
                                and (not detail.get("durable")
                                     or (identity.get("permit_id") == item.execution.permit_id
                                         and identity.get("execution_id") == item.execution.execution_id))):
                            # Owned compensation remains allowed after owner
                            # loss. Its successful scoped DB read can retire a
                            # transport failure without reopening domain scans.
                            owner._clear_scan_diagnostic(domain)
                if releases:
                    made_progress = bool(cleanup_outcome and cleanup_outcome.get("state") in {"done", "superseded"})
                    if not proven:
                        settlement_admission.refresh_resource_scope(owner, item)
            with owner._operation_deadline() as deadline:
                blocks = settlements.cleanup_blocks_permit(item.execution.permit_id, item.execution.execution_id,
                                                          domain=domain, deadline=deadline)
            with owner._LOCK:
                item._durable_pending = bool(blocks)
            if blocks:
                with owner._CONDITION:
                    if owner._scope_is_proven(item) or made_progress:
                        # 本轮成功推进不记作故障，未取得隔离证明时继续阻塞新准入。
                        item.next_attempt = owner.time.monotonic() + (0 if made_progress else 0.05)
                        return
                raise OperationSettlementPending("settlement_durable_cleanup_pending")
        with owner._CONDITION:
            item.inflight = False
            item.error_code = ""
            item.stage = "permit"
            eligible = item.release_requested and owner.release_eligible(item.execution)
            item._release_inflight = eligible
            owner._update_admission()
        if eligible:
            with owner._operation_deadline() as deadline:
                owner._release_execution(item.execution, item.reason, deadline)
            if not getattr(item.execution, "released", False):
                code = getattr(item.execution, "_permit_release_error_code", "")
                if code in owner._PERMANENT_CODES:
                    with owner._LOCK:
                        item.error_code = code
                        item._blocked_error = code
                        item.attempts += 1
                    raise OperationSettlementPending("settlement_permit_unconfirmed")
                raise OperationSettlementPending("settlement_permit_unconfirmed")
            with owner._CONDITION:
                item.released = True
                item.stage = "released"
                owner._EXPECTED.discard(owner._key(item.execution, item.ticket))
    except Exception as exc:
        with owner._CONDITION:
            if not item._blocked_error:
                owner._failure(item, exc)
    finally:
        with owner._CONDITION:
            item.inflight = False
            item._release_inflight = False
            owner._update_admission(permit_released=item.released)
            owner._CONDITION.notify_all()
