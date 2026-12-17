"""核对当前执行独有的线路。证明仅供准入使用，不授权清理或归还许可。"""
from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import NamedTuple


class RouteScope(NamedTuple):
    account_id: int
    resource_family: str
    proof: Mapping


def _matches_child(handle, payload, ticket):
    child = handle.proxy_pool_child
    if child is None:
        # 没有子租约证据的持久租约，须等原句柄确认归还。
        return ("proxy_pool_child" not in payload and not handle._pool_owned
                and (handle._persistent_lease_id is None or handle.release_confirmed))
    if (not isinstance(child, Mapping) or child != payload.get("proxy_pool_child")
            or not handle._pool_owned or child.get("actor_scope") != "owner_process"
            or child.get("provider") != handle.registered_provider
            or child.get("lease_id") != handle._persistent_lease_id):
        return False
    return all(child.get(key) == ticket.get(key)
               for key in ("domain_id", "task_id", "run_id", "run_uuid", "execution_id"))


def _matches_route(item, cleanup, obligation, payload):
    handle = cleanup.handle
    ticket = item.ticket
    return (
        cleanup.blocking and not cleanup.before_transition and cleanup.key == handle.resource_identity
        and handle.actor_scope == "owner_process" and not handle.release_failed
        and handle.run_id == ticket["run_id"] and handle.domain == item.execution.settlement_domain
        and handle.registered_provider and obligation.get("blocks_permit") is True
        and type(payload.get("run_id")) is int and payload["run_id"] == handle.run_id
        and payload.get("execution_id") == ticket["execution_id"]
        and type(payload.get("resource_id")) is int and payload["resource_id"] > 0
        and payload["resource_id"] == handle.resource_id
        and handle.resource_uuid and payload.get("resource_uuid") == handle.resource_uuid
        and obligation.get("resource_identity") == f"operation-resource:{handle.resource_uuid}"
        and _matches_child(handle, payload, ticket)
    )


def owned_route_scope(owner, item, intent, account, family):
    """只接受原终态意图与本进程所有的线路句柄一一对应的正常移交。"""
    from core.accounts.operation_routes import AccountRouteCleanup

    if (intent.kind != "terminal" or not item._callback_started or item.attempts
            or intent.origin.get("lease_requirement") == "step_release_unconfirmed"
            or any(intent.origin.get(key) != value for key, value in item.ticket.items())):
        return None
    handles = {}
    for cleanup in item._cleanups:
        if type(cleanup.handle) is AccountRouteCleanup:
            handles[cleanup.key] = cleanup
        elif not owner._cleanup_account_local(item.execution, cleanup):
            return None
    routes = []
    for obligation in intent.obligations:
        kind = obligation.get("action_kind")
        if kind in {"run_log", "dependency_ready"}:
            continue
        payload = obligation.get("payload")
        if (kind != "resource_release" or not isinstance(payload, Mapping)
                or not isinstance(payload.get("external_id"), str)):
            return None
        cleanup = handles.pop(payload["external_id"], None)
        if cleanup is None or not _matches_route(item, cleanup, obligation, payload):
            return None
        routes.append(MappingProxyType({"provider": cleanup.handle.registered_provider, "payload": payload}))
    if not routes or handles:
        return None
    return RouteScope(account, family, MappingProxyType({
        "transition_id": intent.transition_id, "request_digest": intent.request_digest, "routes": tuple(routes),
    }))
