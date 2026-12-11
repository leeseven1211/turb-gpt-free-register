"""传给持久任务处理器的执行上下文与进度。"""
from __future__ import annotations

import threading
from collections.abc import Mapping
from contextlib import contextmanager
from typing import Any, Iterator

from core.operations.operation_config_snapshot import _stored_config_snapshot, _thaw
from core.operations.operation_context_settlement import OperationContextSettlement
from core.operations.operation_lease import OperationLease, OperationLeaseLost, OperationLeaseUnavailable
from core.operations.operation_progress import OperationTaskReporter
from core.operations.operation_result import OperationResult
from core.operations.runtime import CancellationToken
from core.operations.settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending, SETTLEMENT_CONTROL_ERRORS,
)


class OperationHandlerContext(OperationContextSettlement):
    """Stable execution contract passed to a durable operation handler.

    The handler owns business writeback and calls :meth:`finish` only after
    that writeback is confirmed.  The gateway owns claim, cancellation,
    event reporting, lease cleanup and terminal result persistence.
    """

    def __init__(self, run: Mapping[str, Any], *, execution_id: str) -> None:
        from core.operations import task_gateway

        self.run = _thaw(dict(run))
        self.run_id = int(self.run["id"])
        self.task_id = int(self.run["task_id"])
        self.account_id = int(self.run["account_id"]) if self.run.get("account_id") else None
        self.email = str(self.run.get("email_snapshot") or "")
        self.task_type = str(self.run.get("task_type") or "")
        self.source_system = str(self.run.get("source_system") or "native_operations")
        self.resource_family = str(self.run.get("resource_family") or "openai_interactive")
        self.execution_id = str(execution_id)
        self.cancellation_token = str(self.run.get("cancellation_token") or "")
        self.config_snapshot = _stored_config_snapshot(self.run)
        self.config_revision = self.config_snapshot.get("config_snapshot_revision")
        self.task_reporter = OperationTaskReporter(self.run_id)
        self._token = CancellationToken(
            run_id=self.run_id,
            token=self.cancellation_token,
            checker=lambda run_id, token: self._call_storage("is_run_cancel_requested", run_id, token),
        )
        self._execution = task_gateway._current_settlement_execution(self.run_id, self.execution_id)
        self._domain = getattr(self._execution, "settlement_domain", None)
        self._lease: OperationLease | None = None
        self._leases: list[OperationLease] = []
        self._transition_lock = threading.RLock()
        self._settlement_intent = None
        self._settlement_receipt = None
        self._settlement_control = None
        self._settlement_origin = None
        self._step_release_failed: OperationLease | None = None
        self._settlement_obligations: dict[tuple[str, str], Mapping] = {}
        self._registered_cleanups: dict[str, Any] = {}
        self._finished = False
        self._deferred_result: dict[str, Any] | None = None
        self._last_result: OperationResult | None = None

    def _call_storage(self, name: str, *args, **kwargs):
        from core.operations import task_gateway

        with task_gateway._domain_scope(self._domain):
            return getattr(task_gateway._operation(), name)(*args, **kwargs)

    @property
    def settlement_domain(self):
        """Captured in-memory origin; connection material must never be serialized."""
        return self._domain

    def storage_scope(self, *, deadline=None):
        from core.operations import task_gateway

        return task_gateway._domain_scope(self._domain, deadline=deadline)

    @property
    def finished(self) -> bool:
        return self._finished

    @property
    def deferred(self) -> bool:
        return self._deferred_result is not None

    @property
    def cancellation(self) -> CancellationToken:
        return self._token

    def report(self, **event: Any) -> dict:
        return self.task_reporter.report(**event)

    def record_observation(
        self, *, stage: str, message: str, diagnostic: Mapping[str, Any] | None,
    ) -> dict | None:
        from core.storage.operations.observations import record_native_observation

        with self.storage_scope():
            return record_native_observation(
                self.run_id, execution_id=self.execution_id, stage=stage, message=message, diagnostic=diagnostic,
            )

    def checkpoint(self, message: str = "任务收到取消请求") -> None:
        self.raise_if_settlement_pending()
        if self._lease is not None and not self._lease.released:
            if not self._lease.heartbeat():
                raise OperationLeaseLost("账号 lease 心跳失败，远端结果必须重新核验")
        self._token.checkpoint(message)

    @property
    def execution_fence(self) -> dict[str, Any]:
        """内部仓储在同事务写入前校验当前执行与账号租约。"""
        if self._lease is None or self._lease.released:
            raise OperationLeaseLost("当前执行已没有账号租约，禁止写入任务结果")
        return {"run_id": self.run_id, "execution_id": self.execution_id, "lease_token": self._lease.token}

    def is_cancel_requested(self, *, force: bool = False) -> bool:
        return self._token.requested(force=force)

    def adopt_lease(self, lease: OperationLease, *, scope_kind: str = "final") -> OperationLease:
        with self._transition_lock:
            if scope_kind not in {"step", "final"}:
                raise ValueError("lease scope_kind must be step or final")
            if (lease.run_id != self.run_id or lease.account_id != self.account_id
                    or (lease.domain is not None and self._domain is not None and lease.domain != self._domain)):
                raise OperationSettlementFenced("lease belongs to a different original execution domain")
            if self._settlement_intent is not None:
                raise OperationSettlementConflict("cannot acquire after settlement freeze")
            if any(not item.released or item._heartbeat_thread.is_alive() for item in self._leases):
                raise OperationSettlementPending("previous lease release is unconfirmed")
            lease.scope_kind = scope_kind
            if lease.execution_id is not None and lease.execution_id != self.execution_id:
                raise OperationSettlementFenced("lease belongs to a different original execution")
            if lease.domain is None:
                lease.domain = self._domain
            lease.execution_id = self.execution_id
            self._leases.append(lease)
            self._lease = lease
            if self._execution is not None and getattr(self._execution, "settlement_ticket", None):
                from core.operations import settlement
                settlement.register_lease(self._execution, lease, scope_kind=scope_kind)
            return lease

    def acquire_lease(self, *, resource_family: str | None = None, ttl_seconds: int = 600,
                      scope_kind: str = "step") -> OperationLease:
        from core.operations import task_gateway

        with self._transition_lock:
            if scope_kind not in {"step", "final"}:
                raise ValueError("lease scope_kind must be step or final")
            if self.account_id is None:
                raise ValueError("无 account_id 的操作不能申请账号 lease")
            if self._settlement_intent is not None:
                raise OperationSettlementConflict("cannot acquire after settlement freeze")
            if any(not item.released or item._heartbeat_thread.is_alive() for item in self._leases):
                raise OperationSettlementPending("previous lease release is unconfirmed")
            family = str(resource_family or self.resource_family)
            with task_gateway._domain_scope(self._domain):
                token = task_gateway._operation().acquire_account_lease(account_id=self.account_id,
                    run_id=self.run_id, resource_family=family, ttl_seconds=ttl_seconds)
            if not token:
                raise OperationLeaseUnavailable(
                    f"账号 lease 不可用：account_id={self.account_id} resource_family={family}")
            lease = OperationLease(run_id=self.run_id, account_id=self.account_id,
                resource_family=family, token=token, ttl_seconds=ttl_seconds,
                domain=self._domain, scope_kind=scope_kind, generation=len(self._leases) + 1,
                execution_id=self.execution_id)
            return self.adopt_lease(lease, scope_kind=scope_kind)

    @contextmanager
    def lease(self, *, resource_family: str | None = None, ttl_seconds: int = 600,
              scope_kind: str = "step") -> Iterator[OperationLease]:
        lease = self.acquire_lease(resource_family=resource_family,
                                   ttl_seconds=ttl_seconds, scope_kind=scope_kind)
        try:
            yield lease
        finally:
            if scope_kind == "step":
                self.release_lease()

    def release_lease(self) -> bool:
        with self._transition_lock:
            if self._lease is None:
                return False
            lease = self._lease
            # Once sealed, the original final token belongs to the transition.
            # A finally block must never delete it before receipt confirmation.
            if lease.scope_kind == "final" and self._settlement_intent is not None:
                return False
            try:
                result = lease.release()
            except SETTLEMENT_CONTROL_ERRORS:
                raise
            except Exception as exc:
                if lease.scope_kind == "step" and self._settlement_intent is None:
                    self._step_release_failed = lease
                    # Never resume the next business step after unknown DELETE.
                    # Preserve completed-step facts separately from remote-result
                    # uncertainty; this conservative result is storage-fenced.
                    self.finish(OperationResult("attention_required", {
                        "reason": "step_lease_release_unconfirmed",
                        "scope_id": lease.scope_id, "scope_kind": "step",
                        "completed_steps_preserved": True,
                    }, "步骤租约释放尚未确认，后续步骤未执行"))
                raise OperationSettlementPending("original lease release remains unconfirmed") from None
            if lease.released and not lease._heartbeat_thread.is_alive():
                self._lease = None
            return result

    def register_resource(self, **kwargs: Any) -> dict:
        return self._call_storage("register_resource", self.run_id, **kwargs)

    def release_resource(self, resource_id: int, **kwargs: Any) -> bool:
        return bool(self._call_storage("release_resource", int(resource_id), **kwargs))

    def remote_request_started(
        self,
        action: str,
        *,
        intent_kind: str = "remote_write",
        request_id: str | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> dict:
        """Persist a remote request boundary before invoking the remote API.

        ``detail`` is for non-sensitive routing/request metadata only.  The
        storage boundary scrubs it and fences the update by this execution and
        its current account lease.
        """
        return self._call_storage("record_remote_intent",
            self.run_id,
            execution_id=self.execution_id,
            lease_token=self._lease.token if self._lease and not self._lease.released else None,
            action=str(action or "remote_operation"),
            intent_kind=str(intent_kind or "remote_write"),
            request_id=request_id,
            detail=dict(detail or {}),
        )

    def remote_request_receipt(
        self,
        *,
        outcome: str | None = None,
        receipt_state: str | None = None,
        action: str | None = None,
        request_id: str | None = None,
        detail: Mapping[str, Any] | None = None,
    ) -> dict:
        """Persist a remote response without treating it as task success.

        ``received``/``response_received``/``response_observed`` (and the
        compatibility alias ``accepted``) only mean that an HTTP/remote
        response was observed. ``local_commit_required`` means the remote
        side may have accepted the write but local persistence is incomplete.
        ``confirmed`` is reserved for a receipt whose detail explicitly marks
        ``remote_result_confirmed``, ``local_business_writeback_confirmed``
        and ``local_readback_confirmed``. A receipt on a crashed non-terminal
        run still remains reconciliation-required rather than being replayed
        blindly.
        """
        return self._call_storage("record_remote_receipt",
            self.run_id,
            execution_id=self.execution_id,
            lease_token=self._lease.token if self._lease and not self._lease.released else None,
            outcome=str(outcome or "unknown"),
            receipt_state=receipt_state,
            action=action,
            request_id=request_id,
            detail=dict(detail or {}),
        )

    @property
    def last_result(self) -> OperationResult | None:
        return self._last_result
