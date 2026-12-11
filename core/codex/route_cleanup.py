"""Codex OAuth 执行结束后的原代理释放与确认。"""
from __future__ import annotations

import threading
from collections.abc import Mapping

from core.operations.settlement_contracts import OperationSettlementPending
from core.storage.operations import common, runtime as operation_task_store
from core.storage.proxy import settlement_reads


class _RouteCleanup:
    """执行中的原路由句柄，登记保留至确认释放。"""

    def __init__(self, route, run_id: int, resource_id: int | None, *, domain=None) -> None:
        self.route = route
        self.run_id = int(run_id)
        self.resource_id = int(resource_id) if resource_id is not None else None
        self.proxy_pool_child = None
        self.domain = domain
        self.released = False
        self.physical_released = False
        self._provider_returned = False
        lease = getattr(route, "lease", None)
        lease_id = getattr(lease, "lease_id", None)
        metadata = getattr(lease, "metadata", None)
        self._persistent_lease_id = (
            str(lease_id) if lease_id is not None and isinstance(metadata, Mapping)
            and (metadata.get("persistent_lease") or metadata.get("pool_resource_id")) else None
        )
        self._lock = threading.RLock()

    def release(self, *, deadline=None) -> bool:
        with self._lock:
            if self.released:
                return True
            if not self.physical_released:
                if not self._provider_returned:
                    result = self.route.release(reason=f"codex-operation-{self.run_id}")
                    if result is False:
                        raise OperationSettlementPending("Codex route release unconfirmed")
                    self._provider_returned = True
                if self._persistent_lease_id is not None:
                    with common.settlement_scope(self.domain, deadline=deadline):
                        row = settlement_reads.original_lease(self._persistent_lease_id, deadline=deadline)
                    if not row or row.get("state") not in {"released", "recent"}:
                        raise OperationSettlementPending("Codex original proxy release unconfirmed")
                self.physical_released = True
            if self.resource_id is not None:
                with common.settlement_scope(self.domain, deadline=deadline):
                    if not operation_task_store.release_resource(self.resource_id, state="released"):
                        raise OperationSettlementPending("Codex route resource release unconfirmed")
            self.released = True
            return True
