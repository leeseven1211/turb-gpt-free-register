"""任务原执行的收据、清理和终态提交。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from core.operations.operation_config_snapshot import _thaw
from core.operations.operation_result import OperationResult, _coerce_operation_result
from core.operations.settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending, SETTLEMENT_CONTROL_ERRORS,
    same_intent, seal_intent, thaw as settlement_thaw,
)


class OperationResourceCleanupPending(OperationSettlementPending):
    """Exact registered local cleanup stopped business before a result existed."""

    def __init__(self, *, cleanup, resource_identity: str, facts: Mapping[str, Any] | None = None):
        if not resource_identity or not isinstance(resource_identity, str):
            raise ValueError("cleanup resource identity is required")
        if facts is not None and not isinstance(facts, Mapping):
            raise TypeError("cleanup facts must be a mapping")
        from core.storage.operations.policy import scrub_operation_data
        self.cleanup = cleanup
        self.resource_identity = resource_identity
        self.facts = seal_intent(kind="terminal", origin={}, payload=scrub_operation_data(_thaw(facts or {}))).payload
        super().__init__("registered_resource_cleanup_pending")


class OperationContextSettlement:
    """在同一个执行上下文中冻结并确认原结算意图。"""

    def _origin(self) -> dict:
        if self._settlement_origin is not None:
            return settlement_thaw(self._settlement_origin)
        ticket = getattr(self._execution, "settlement_ticket", None)
        origin = _thaw(ticket or {})
        origin.update(run_id=self.run_id, task_id=self.task_id, execution_id=self.execution_id)
        active = self._lease if self._lease is not None and not self._lease.released else None
        # A final scope remains a required original fence even after a caller
        # physically released its handle. Never downgrade it to no-lease authority.
        if active is None:
            active = next((item for item in reversed(self._leases) if item.scope_kind == "final"), None)
        origin["lease_token"] = active.token if active else None
        origin["lease_requirement"] = ("final" if active else "steps_confirmed" if self._leases
                                       else "accountless" if self.account_id is None else "not_acquired")
        if self._step_release_failed is not None:
            failed = self._step_release_failed
            origin.update(lease_requirement="step_release_unconfirmed", lease_token=failed.token,
                          scope_id=failed.scope_id, scope_kind="step", generation=failed.generation)
        origin["leases"] = [{"scope_id": lease.scope_id, "scope_kind": lease.scope_kind,
            "generation": lease.generation, "run_id": lease.run_id, "account_id": lease.account_id,
            "resource_family": lease.resource_family, "lease_token": lease.token,
            "state": lease.state} for lease in self._leases]
        return origin

    def add_settlement_obligation(self, action_kind: str, *, resource_identity: str,
                                  payload: Mapping[str, Any], blocks_permit: bool = True) -> Mapping:
        """Declare an audited typed local tail before freezing terminal/defer."""
        allowed = {"run_log", "dependency_ready", "completion_dependency", "codex_refresh_marker",
                   "resource_release"}
        if action_kind not in allowed or not resource_identity or len(str(resource_identity)) > 1000:
            raise ValueError("unsupported settlement obligation")
        if not isinstance(payload, Mapping):
            raise TypeError("settlement obligation payload must be a mapping")
        with self._transition_lock:
            if self._settlement_intent is not None:
                raise OperationSettlementConflict("settlement intent already frozen")
            from core.storage.operations.policy import scrub_operation_data
            safe_payload = scrub_operation_data(_thaw(payload))
            item = settlement_thaw(seal_intent(kind="terminal", origin={}, payload={
                "action_kind": action_kind, "resource_identity": str(resource_identity),
                "payload": safe_payload, "blocks_permit": bool(blocks_permit),
            }).payload)
            key = (action_kind, str(resource_identity))
            old = self._settlement_obligations.get(key)
            if old is not None and old != item:
                raise OperationSettlementConflict("conflicting settlement obligation")
            self._settlement_obligations[key] = item
            return _thaw(item)

    def register_cleanup(self, cleanup, *, key: str, blocking: bool = True,
                         before_transition: bool = False):
        """Transfer one exact live local handle, never an arbitrary callback."""
        if self._execution is None or not getattr(self._execution, "settlement_ticket", None):
            raise OperationSettlementFenced("local cleanup requires an admission responsibility")
        from core.operations import settlement
        registered = settlement.register_cleanup(self._execution, cleanup, key=key, blocking=blocking,
                                                 before_transition=before_transition)
        self._registered_cleanups[key] = cleanup
        return registered

    def finish_cleanup_failure(self, error: OperationResourceCleanupPending) -> dict:
        """Seal a technical exit only for a precise already-owned local handle."""
        from core.operations import task_gateway

        with self._transition_lock:
            # A later resource failure cannot replace an original terminal or
            # deferral, including a confirmed result returned by the database.
            self.raise_if_settlement_pending()
            if self.deferred:
                return _thaw(self._deferred_result)
            if self.finished and self.last_result is not None:
                return task_gateway._operation_handler_result_payload(self, self.last_result)
            if (not isinstance(error, OperationResourceCleanupPending)
                    or self._registered_cleanups.get(error.resource_identity) is not error.cleanup):
                raise OperationSettlementFenced("cleanup signal does not belong to this execution")
            from core.operations import settlement
            owner = settlement.responsibility(self._execution)
            if (owner is None or not any(item.key == error.resource_identity and item.handle is error.cleanup
                                         for item in owner._cleanups)):
                raise OperationSettlementFenced("cleanup responsibility is unproved")
            stored = self.run.get("result_summary")
            summary = _thaw(stored) if isinstance(stored, Mapping) else {}
            summary.update(settlement_thaw(error.facts))
            summary.setdefault("cause_code", "resource_release_unconfirmed")
            if str(summary.get("outcome") or "").lower() not in {"request_unknown", "attention_required"}:
                summary["outcome"] = "resource_cleanup_pending"
            summary["automatic_business_retry"] = False
            summary["cleanup_resource_identity"] = error.resource_identity
            self.finish(OperationResult("attention_required", summary,
                "原资源释放尚未确认，后续业务步骤未执行"))
            return task_gateway._operation_handler_result_payload(self, self.last_result)

    register_settlement_obligation = add_settlement_obligation

    def _submit_transition(self, *, kind: str, payload: Mapping[str, Any]) -> dict:
        from core.operations import task_gateway

        with self._transition_lock:
            origin = self._origin()
            candidate = seal_intent(kind=kind, origin=origin, payload=payload,
                obligations=tuple(self._settlement_obligations.values()),
                transition_id=self._settlement_intent.transition_id if self._settlement_intent else None)
            if self._settlement_intent is not None:
                if not same_intent(self._settlement_intent, candidate):
                    raise OperationSettlementConflict("execution already owns a different settlement intent")
                if self._settlement_receipt is not None:
                    from core.operations import settlement
                    responsibility = (settlement.responsibility(self._execution)
                        if self._execution is not None and getattr(self._execution, "settlement_ticket", None) else None)
                    if responsibility is None or responsibility._blocked_cleanup is None:
                        return _thaw(self._settlement_receipt)
                    # Only explicit confirmation of this exact cached intent
                    # may rearm its recorded original cleanup. It never
                    # resubmits the transition or reenters a business callback.
                    cached = self._settlement_receipt
                    authoritative = responsibility.receipt or {}
                    if (not same_intent(responsibility.intent, candidate)
                            or cached.get("transition_id") != candidate.transition_id
                            or cached.get("request_digest") != candidate.request_digest
                            or authoritative != cached
                            or responsibility._blocked_cleanup.get("receipt_id") != cached.get("receipt_id")):
                        raise OperationSettlementConflict("cleanup retry cached receipt identity mismatch")
            else:
                self._settlement_intent = candidate
                self._settlement_origin = candidate.origin
            intent = self._settlement_intent

            def submit(frozen, deadline):
                # Nonparticipants keep the native repository contract. Only
                # these local storage operations can run again on confirmation.
                values = settlement_thaw(frozen.payload)
                values.pop("subtype", None)
                run_id = values.pop("run_id")
                with task_gateway._domain_scope(self._domain, deadline=deadline):
                    row = (task_gateway._operation().finish_run(run_id, **values) if frozen.kind == "terminal"
                           else task_gateway._operation().requeue_claimed_run(run_id, **values))
                if row is None:
                    raise OperationSettlementFenced("original execution no longer owns transition")
                return row

            if self._execution is not None and getattr(self._execution, "settlement_ticket", None):
                from core.operations.native_terminal_submit import NativeTerminalSubmit
                submit = NativeTerminalSubmit.for_execution(self._execution, domain=self._domain)

            try:
                if self._execution is not None and getattr(self._execution, "settlement_ticket", None):
                    from core.operations import settlement
                    receipt = settlement.settle(self._execution, intent, submit)
                else:
                    receipt = submit(intent, None)
            except SETTLEMENT_CONTROL_ERRORS as exc:
                self._settlement_control = exc
                raise
            except PermissionError as exc:
                self._settlement_control = OperationSettlementFenced("original execution transition rejected")
                raise OperationSettlementFenced("original execution transition rejected") from None
            except Exception as exc:
                raise OperationSettlementPending("original settlement awaits local persistence") from None
            self._settlement_receipt = _thaw(receipt)
            # Atomic terminal/defer removes only the captured final token. Step
            # release remains its own confirmed transaction before next action.
            if self._lease is not None and self._lease.scope_kind == "final":
                self._lease.mark_release_confirmed(receipt)
            return _thaw(receipt)

    def raise_if_settlement_pending(self) -> None:
        if self._settlement_intent is not None and self._settlement_receipt is None:
            if self._settlement_control is not None:
                raise self._settlement_control
            raise OperationSettlementPending("original settlement remains pending")

    def defer(self, *, delay_seconds: float, reason: str,
              data: Mapping[str, Any] | None = None, stage: str = "remote_sync") -> dict[str, Any]:
        """Freeze one same-Run deferral; retries only confirm this exact intent."""
        from core.operations import task_gateway

        with self._transition_lock:
            if self._settlement_intent is None:
                self.checkpoint()
            token = self._origin().get("lease_token")
            receipt = self._submit_transition(kind="defer", payload={
                "run_id": self.run_id, "execution_id": self.execution_id, "lease_token": token,
                "reason": str(reason), "delay_seconds": delay_seconds,
                "data": _thaw(data) if data is not None else None, "stage": stage,
            })
            actual = receipt.get("actual_result") or receipt
            actual_status = str(actual.get("status") or "queued")
            if actual_status != "queued":
                summary = actual.get("result_summary") if isinstance(actual.get("result_summary"), Mapping) else {}
                message = str(actual.get("message") or actual.get("error_message") or "")
                error = None if summary.get("outcome") == "request_unknown" else actual.get("error_message")
                self._last_result = OperationResult._from_receipt(
                    actual_status, _thaw(summary), message, error, receipt=actual,
                )
                self._finished = True
                return task_gateway._operation_handler_result_payload(self, self._last_result)
            self._deferred_result = {"status": "deferred", "ok": False,
                "database_status": actual.get("status") or "queued", "task_id": self.task_id,
                "run_id": self.run_id, "source_system": self.source_system, "reason": str(reason)}
            task_gateway.notify_dispatch()
            return _thaw(self._deferred_result)

    def finish(self, result: OperationResult | Mapping[str, Any] | None = None, *,
               status: str | None = None, message: str = "",
               result_summary: Mapping[str, Any] | None = None, error: str | None = None,
               diagnostic: Mapping[str, Any] | None = None) -> dict:
        with self._transition_lock:
            normalized = _coerce_operation_result(result, status=status, message=message,
                                                  result_summary=result_summary, error=error, diagnostic=diagnostic)
            db_status = "attention_required" if normalized.status == "request_unknown" else normalized.status
            summary = _thaw(normalized.summary)
            summary.setdefault("execution_id", self.execution_id)
            origin = self._origin()
            summary.setdefault("lease_owner", self.execution_id if origin.get("lease_token") else "released")
            if normalized.status == "request_unknown":
                summary.setdefault("outcome", "request_unknown")
                summary.setdefault("reconcile_required", True)
            payload = {
                "run_id": self.run_id, "status": db_status, "message": normalized.message,
                "result_summary": summary, "error": normalized.error,
                "execution_id": self.execution_id, "lease_token": origin.get("lease_token"),
            }
            if normalized.diagnostic is not None:
                payload["diagnostic"] = settlement_thaw(normalized.diagnostic)
            receipt = self._submit_transition(kind="terminal", payload=payload)
            row = receipt.get("actual_result") or receipt.get("result") or receipt
            actual_status = str(row.get("status") or db_status)
            actual_summary = _thaw(row.get("result_summary") if isinstance(row.get("result_summary"), Mapping) else summary)
            actual_message = str(row.get("message") or row.get("error_message") or normalized.message)
            actual_error = row.get("error_message", row.get("error", normalized.error))
            self._last_result = OperationResult._from_receipt(
                actual_status, actual_summary, actual_message, actual_error, receipt=row,
            )
            self._finished = True
            return _thaw(row)
