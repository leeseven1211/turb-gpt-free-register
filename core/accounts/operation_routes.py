"""账号执行中的代理资源登记、释放与本地确认。"""
from __future__ import annotations

import threading
import uuid
from collections.abc import Mapping
from contextlib import nullcontext
from datetime import datetime, timedelta
from typing import Any

from core import operation_task_store
from core.operations import task_gateway
from core.operations.proxy_resources import capture_proxy_pool_child
from core.storage.proxy import account_route_settlement


class AccountRouteCleanup:
    """Retain one original route and confirm its exact local release."""

    def __init__(self, route, *, run_id: int, domain=None, actor_scope="external") -> None:
        self.route = route
        self.run_id = int(run_id)
        self.domain = domain
        self.actor_scope = actor_scope
        self.registered_provider = ""
        self.release_failed = False
        self.resource_identity = f"account-route:{self.run_id}:{uuid.uuid4().hex}"
        self._cleanup_facts = {}
        self.resource_id = None
        self.resource_uuid = None
        self.proxy_pool_child = None
        self.release_confirmed = False
        self._provider_returned = False
        self._physical_confirmed = False
        self._reason = None
        self._fault = None
        self._recent_until = None
        self._lock = threading.RLock()
        lease = getattr(route, "lease", None)
        lease_id = getattr(lease, "lease_id", None)
        metadata = getattr(lease, "metadata", None)
        self._persistent_lease_id = (
            str(lease_id) if lease_id is not None and isinstance(metadata, Mapping)
            and (metadata.get("persistent_lease") or metadata.get("pool_resource_id")) else None
        )
        self._pool_owned = bool(isinstance(metadata, Mapping) and metadata.get("pool_resource_id"))
        self._recent_ttl = max(0, int(metadata.get("recent_ttl") or 0)) if isinstance(metadata, Mapping) else 0

    def __getattr__(self, name):
        # Preserve the existing route read surface (proxy_url/public_dict).
        return getattr(self.route, name)

    def record_cleanup_facts(self, facts: Mapping[str, Any]) -> None:
        """Capture only observed facts before an intermediate release boundary."""
        from core.operations.settlement_contracts import seal_intent, thaw
        from core.storage.operations.policy import scrub_operation_data

        self._cleanup_facts = thaw(seal_intent(
            kind="terminal", origin={}, payload=scrub_operation_data(dict(facts)),
        ).payload)

    def _read_original(self, *, deadline=None):
        return account_route_settlement.read_original(self._persistent_lease_id, deadline=deadline)

    def _retry_original(self, *, lease_id=None, deadline=None) -> None:
        """重试原租约行的释放写入，沿用原冷却期限和结算截止时间。"""
        account_route_settlement.retry_original_release(
            str(lease_id or self._persistent_lease_id or ""),
            recent_until=self._recent_until, reason=self._reason, deadline=deadline,
        )

    def release(self, reason=None, *, fault=None, deadline=None) -> bool:
        from core.storage.operations.common import settlement_scope

        with self._lock:
            if self.release_confirmed:
                return True
            if self._reason is None:
                self._reason = str(reason or f"account-route-{self.run_id}")
                self._fault = bool(fault)
                if self._recent_ttl:
                    self._recent_until = (datetime.now() + timedelta(seconds=self._recent_ttl)).isoformat(timespec="seconds")
            scope = settlement_scope(self.domain, deadline=deadline) if self.domain is not None else nullcontext()
            try:
                with scope:
                    if not self._physical_confirmed:
                        if not self._provider_returned:
                            result = self.route.release(reason=self._reason, fault=self._fault)
                            if result is False:
                                raise task_gateway.OperationSettlementPending("account_route_release_unconfirmed")
                            self._provider_returned = True
                        if self._persistent_lease_id:
                            row = self._read_original(deadline=deadline)
                            if not row or row.get("state") not in {"released", "recent"}:
                                if not self._pool_owned and row is not None:
                                    # The provider may already have marked its
                                    # in-memory handle released while swallowing
                                    # SQL failure. Retry only the original local
                                    # ledger command, never provider/business.
                                    metadata = row.get("data")
                                    shared = bool(row.get("allow_reuse") or (
                                        isinstance(metadata, Mapping) and metadata.get("allow_reuse")
                                    ))
                                    expiry = row.get("recent_until") if row.get("state") == "recent" else row.get("expires_at")
                                    if shared or expiry and str(expiry) <= datetime.now().isoformat(timespec="seconds"):
                                        self._recent_until = None
                                    self._retry_original(lease_id=self._persistent_lease_id, deadline=deadline)
                                    row = self._read_original(deadline=deadline)
                                if not row or row.get("state") not in {"released", "recent"}:
                                    raise task_gateway.OperationSettlementPending("account_original_proxy_release_unconfirmed")
                        self._physical_confirmed = True
                    if self.resource_id is not None:
                        if not operation_task_store.release_resource(self.resource_id, state="released"):
                            raise task_gateway.OperationSettlementPending("account_route_resource_release_unconfirmed")
                    self.release_confirmed = True
                    return True
            except (task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                self.release_failed = True
                raise
            except Exception as exc:
                self.release_failed = True
                raise task_gateway.OperationResourceCleanupPending(
                    cleanup=self, resource_identity=self.resource_identity, facts=self._cleanup_facts,
                ) from exc


def own_account_route(context, route, *, purpose: str, actor_scope: str = "external"):
    """Register the exact route before reporting/using it or persisting metadata."""
    if context is None or isinstance(route, AccountRouteCleanup):
        return route
    cleanup = AccountRouteCleanup(
        route, run_id=context.run_id, domain=getattr(context, "settlement_domain", None), actor_scope=actor_scope,
    )
    identity = cleanup.resource_identity
    context.register_cleanup(cleanup, key=identity, blocking=True)
    try:
        cleanup.registered_provider = str(getattr(route, "provider", "") or "")
        cleanup.proxy_pool_child = capture_proxy_pool_child(route, context, actor_scope=actor_scope)
        detail = {"execution_id": str(getattr(context, "execution_id", "")), "purpose": str(purpose)}
        if actor_scope == "owner_process":
            detail["actor_scope"] = actor_scope
        if cleanup.proxy_pool_child is not None:
            detail["proxy_pool_child"] = dict(cleanup.proxy_pool_child)
        resource = operation_task_store.register_resource(
            context.run_id, resource_type="proxy_lease", provider=cleanup.registered_provider,
            external_id=identity,
            detail=detail,
        )
        cleanup.resource_id = int(resource["id"])
        cleanup.resource_uuid = str(resource["resource_uuid"])
        payload = {
            "resource_id": cleanup.resource_id, "resource_uuid": cleanup.resource_uuid,
            "run_id": context.run_id, "execution_id": str(getattr(context, "execution_id", "")),
            "external_id": identity,
        }
        if cleanup.proxy_pool_child is not None:
            payload["proxy_pool_child"] = dict(cleanup.proxy_pool_child)
        context.add_settlement_obligation(
            "resource_release", resource_identity=f"operation-resource:{cleanup.resource_uuid}",
            payload=payload,
            blocks_permit=True,
        )
    except (task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        cleanup.record_cleanup_facts({
            "operation_stage": "resource_registration", "completed_steps": [],
            "observed_steps": [], "unexecuted_steps": [str(purpose)],
        })
        raise task_gateway.OperationResourceCleanupPending(
            cleanup=cleanup, resource_identity=identity, facts=cleanup._cleanup_facts,
        ) from exc
    return cleanup
