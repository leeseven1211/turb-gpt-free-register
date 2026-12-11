"""收尾单次查活执行持有的资源。"""
from __future__ import annotations

from types import ModuleType


def _finish_execution_cleanup(
    entry: ModuleType,
    *,
    account_id: int,
    account_route,
    result: dict | None,
    force_refresh: bool,
    final_network_failure: dict | None,
    release_queue_slot: bool,
    debug_activation,
    debug_cancelled: bool,
) -> None:
    """依原顺序释放资源，资源所属对象继续由服务持有。"""
    if account_route is not None:
        if entry._is_proxy_transport_failure(result) or force_refresh and final_network_failure:
            account_route.release(reason=f"live-check-{account_id}", fault=True)
        else:
            account_route.release(reason=f"live-check-{account_id}")
    with entry._LOCK:
        entry._RUNNING.discard(int(account_id))
    if release_queue_slot:
        entry._QUEUE_SLOTS.release()
    if debug_activation is not None:
        from core.operations import debug as operation_debug

        operation_debug.deactivate(
            debug_activation,
            status="cancelled" if debug_cancelled else "success" if (result or {}).get("ok") else "failed",
        )
