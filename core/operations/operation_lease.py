"""账号租约的原属域、心跳与准确释放。"""
from __future__ import annotations

import hashlib
import logging
import threading
import time
import uuid
from collections.abc import Mapping
from contextlib import nullcontext

logger = logging.getLogger("core.operations.task_gateway")


class OperationLeaseUnavailable(RuntimeError):
    """Run 已认领，账号或资源租约暂时忙。"""


class OperationLeaseLost(RuntimeError):
    """执行期间 Worker 已失去原租约。"""


def _domain_scope(domain, *, deadline=None):
    if domain is None:
        return nullcontext()
    from core.storage.operations.common import settlement_scope
    return settlement_scope(domain, deadline=deadline)


def _current_settlement_execution(run_id, execution_id):
    from core.operations import concurrency
    execution = concurrency.current_execution()
    if (execution is not None and str(execution.execution_id) == str(execution_id)
            and int(execution.claimed_run.get("id") or 0) == int(run_id)):
        return execution
    return None


class OperationLease:
    """Exact original lease handle; failed DELETE never gives up ownership."""

    def __init__(self, *, run_id: int, account_id: int, resource_family: str,
                 token: str, ttl_seconds: int = 600, domain=None,
                 scope_kind: str = "step", scope_id: str | None = None,
                 generation: int = 1, execution_id: str | None = None) -> None:
        if scope_kind not in {"step", "final"}:
            raise ValueError("lease scope_kind must be step or final")
        if not token:
            raise ValueError("an exact lease token is required")
        self.run_id = int(run_id)
        self.account_id = int(account_id)
        self.resource_family = str(resource_family)
        self.token = str(token)
        self.domain = domain
        self.scope_kind = scope_kind
        self.scope_id = scope_id or str(uuid.uuid4())
        self.generation = int(generation)
        self.execution_id = str(execution_id) if execution_id is not None else None
        self.ttl_seconds = max(60, min(24 * 60 * 60, int(ttl_seconds or 600)))
        self._state = "held"
        self._released = False
        self._state_lock = threading.RLock()
        self._heartbeat_lost = False
        self._heartbeat_stop = threading.Event()
        self._heartbeat_interval = max(0.5, min(30.0, self.ttl_seconds / 3.0))
        self._heartbeat_thread = threading.Thread(target=self._heartbeat_loop,
            name=f"operation-lease-{self.run_id}", daemon=True)
        self._heartbeat_thread.start()

    @property
    def state(self) -> str:
        with self._state_lock:
            return self._state

    @property
    def released(self) -> bool:
        with self._state_lock:
            return self._state == "release_confirmed"

    @property
    def lost(self) -> bool:
        return self._heartbeat_lost

    def heartbeat(self, *, ttl_seconds: int | None = None) -> bool:
        # Same lock spans the I/O: renewal cannot race after an exact DELETE.
        from core.operations import task_gateway

        with self._state_lock:
            if self._state != "held" or self._heartbeat_lost:
                return False
            ttl = max(60, min(24 * 60 * 60, int(ttl_seconds or self.ttl_seconds)))
            try:
                with task_gateway._domain_scope(self.domain):
                    alive = bool(task_gateway._operation().heartbeat_run(self.run_id, self.token, ttl_seconds=ttl))
            except Exception:
                logger.error("operation lease heartbeat unavailable: run_id=%s", self.run_id)
                alive = False
            if not alive:
                self._heartbeat_lost = True
            return alive

    def _heartbeat_loop(self) -> None:
        while not self._heartbeat_stop.wait(self._heartbeat_interval):
            if not self.heartbeat(ttl_seconds=self.ttl_seconds):
                return

    def mark_release_confirmed(self, receipt=None) -> bool:
        """Called only after exact DELETE commit or authoritative settlement receipt."""
        with self._state_lock:
            changed = self._state != "release_confirmed"
            self._state = "release_confirmed"
            self._released = True
            self._heartbeat_stop.set()
            return changed

    def mark_disposition_confirmed(self, disposition) -> bool:
        """Accept proved old-token absence, never original terminal success.

        The coordinator first checks the full original intent against this
        separate administrative disposition. This handle independently checks
        its exact captured domain, Run, execution and token fingerprint.
        """
        if (not isinstance(disposition, Mapping)
                or disposition.get("disposition_kind") != "live_superseded"
                or disposition.get("original_intent_committed") is not False
                or disposition.get("lease_disposition") != "exact_original_token_absent"
                or int(disposition.get("run_id") or 0) != self.run_id
                or disposition.get("lease_fingerprint") != hashlib.sha256(self.token.encode()).hexdigest()
                or (self.domain is not None and disposition.get("domain_id") != self.domain.domain_id)
                or (self.execution_id is not None and disposition.get("execution_id") != self.execution_id)):
            raise ValueError("unproved original lease disposition")
        # This changes only the exact resource fact; no context result/receipt.
        return self.mark_release_confirmed()

    def join(self, *, deadline=None) -> bool:
        thread = self._heartbeat_thread
        if thread is threading.current_thread():
            return False
        timeout = max(0.0, deadline - time.monotonic()) if deadline is not None else min(1.0, self._heartbeat_interval)
        thread.join(timeout=timeout)
        return not thread.is_alive()

    def release(self, *, deadline=None) -> bool:
        from core.operations import task_gateway

        with self._state_lock:
            changed = self._state != "release_confirmed"
            if changed:
                self._state = "release_pending"
                self._heartbeat_stop.set()
                with task_gateway._domain_scope(self.domain, deadline=deadline):
                    task_gateway._operation().release_account_lease(self.run_id, self.token)
                # Zero rows proves the exact old token absent after confirmed
                # commit. Unknown ACK keeps pending and retains this handle.
                self.mark_release_confirmed()
        # A heartbeat already waiting for the state lock must physically exit;
        # joining under that lock would deadlock its final state check.
        joined = self.join(deadline=deadline)
        return changed and joined

    def __enter__(self) -> "OperationLease":
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.release()
