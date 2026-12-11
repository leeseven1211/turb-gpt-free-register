"""在业务事务中持久保存使用证据；Butler v2 不接收注册结果报告。"""
from __future__ import annotations

import hashlib
import logging
import threading

from core.storage import records as record_store
from core.storage.email import butler_usage_queue as queue
from core.storage.email.butler_usage_queue import (
    _address,
    claim_next as _claim_next,
    finish_event as _finish,
    has_success as has_success,
)

logger = logging.getLogger('core.email_usage_reports')
_IGNORED = {"request_unknown", "unknown", "running", "reserved", "available"}
_SUCCESS = {"used", "success", "succeeded", "registered"}
_worker_lock = threading.Lock()
_worker: threading.Thread | None = None
_stop = threading.Event()


def _route(address, source, row, cursor):
    """只使用完整且已持久化的收件身份。"""
    row = dict(row or {})
    conn = cursor.connection
    legacy_identity = str(row.get("acquisition_id") or "") if _address(row.get("address")) == address else ""
    profile_id = row.get("local_inbox_profile_id") or row.get("inbox_profile_id") or (row.get("derivation_policy") or {}).get("inbox_profile_id")
    if not profile_id:
        allocation = queue.read_allocation(address, conn=conn)
        if allocation:
            profile_id = allocation.get("inbox_profile_id")
            legacy_identity = str(allocation.get("acquisition_id") or "")
    profile = queue.read_profile(profile_id, conn=conn) if profile_id else None
    if profile is None and not profile_id:
        from core.email.email_butler.client import _hme_profile_key
        profile = queue.read_profile_by_key(_hme_profile_key(address), conn=conn)
    if profile:
        identity = profile.get("butler_identity") or {}
        if profile.get("connector") != "forward_butler" or (source not in {"icloud_hide", "email_butler"} and identity.get("provider") != "icloud_hme" and row.get("provider") != "icloud_hme"):
            return None
        locator = profile.get("inbox_locator") or {}
        if _address(identity.get("email")) != address:
            identity = {}
        return {"profile_id": profile["id"], "api_base": str(locator.get("api_base") or ""),
            "credential_ref": str(profile.get("credential_ref") or ""), "identity": identity,
            "operation_identity": legacy_identity,
            "route_state": profile.get("state"), "handoff": row.get("butler_handoff") or {}}
    # 固定收件配置上线前已确认的 HME 领取仍沿用原连接。
    intent = queue.read_legacy_hme_intent(address, conn=conn)
    if intent:
        mailbox = intent.get("mailbox") or {}
        if mailbox.get("provider") == "icloud_hme":
            return {"profile_id": None, "api_base": intent["api_base"], "credential_ref": intent["credential_ref"],
                "identity": {"acquisition_id": intent["acquisition_id"]}, "route_state": "active", "handoff": {}}
    if profile_id and source == "icloud_hide":
        return {"profile_id": profile_id, "api_base": "", "credential_ref": "", "identity": {},
            "route_state": "missing", "handoff": row.get("butler_handoff") or {}}
    return None


def enqueue(email, *, status, source, row=None, claim=None, cursor=None):
    """在调用方事务中写入证据，兼容旧入口独立开启事务。"""
    state, address = str(status or "").strip().lower(), _address(email)
    if not address or state in _IGNORED:
        return None
    if cursor is None:
        with record_store.transaction() as conn, conn.cursor() as current:
            return enqueue(address, status=state, source=source, row=row, claim=claim, cursor=current)
    route = _route(address, source, row, cursor)
    if route is None:
        return None
    queue.lock_address(cursor, address)
    result = "ok" if state in _SUCCESS else "provider_error"
    if result != "ok" and has_success(address, cursor=cursor):
        return None
    handoff = route["handoff"]
    identity = str(handoff.get("acquisition_id") or route.get("operation_identity") or route["identity"].get("acquisition_id") or address)
    operation_id = hashlib.sha256(f"turb-hme:{identity}:{result}".encode()).hexdigest()
    event_key = hashlib.sha256(f"{route['api_base']}:{operation_id}".encode()).hexdigest()
    payload = {"email": address, "status": result, "service": "openai", "consumer": "turb-gpt-register",
        "message": "Turb 注册结果：" + ("已使用" if result == "ok" else "失败"), "operation_id": operation_id}
    # 使用证据的归属沿用永久远端交接记录。
    for key in ("acquisition_id", "owner_kind", "owner_id"):
        if handoff.get(key):
            payload[key] = str(handoff[key])
    return queue.persist_evidence({
        "event_key": event_key, "operation_id": operation_id, "address_norm": address, "source": source,
        "result": result, "state": "local_only", "attempts": 0,
        "profile_id": route["profile_id"], "api_base": route["api_base"], "credential_ref": route["credential_ref"],
        "payload": payload, "last_error": None, "delivery_reason": "usage_report_unsupported",
    }, cursor=cursor)


def record_legacy_result(email, *, status, source="icloud_hide", note=None):
    """在同一事务中保存历史子邮箱结果及完整地址的 HME 使用证据。"""
    address, state = _address(email), str(status or "").strip().lower()
    with record_store.transaction() as conn, conn.cursor() as cur:
        row = queue.lock_legacy_allocation(address, source, cursor=cur)
        if not row:
            return False
        if state in _IGNORED:
            return True
        queue.lock_address(cur, address)
        if state not in _SUCCESS and has_success(address, cursor=cur):
            return True
        changes = {"last_task_outcome": "used" if state in _SUCCESS else state}
        if state in _SUCCESS:
            changes["state"] = "used"
        elif state == "replaced":
            changes["state"] = "replaced"
        elif state in {"disabled", "retired"}:
            changes["state"] = "retired"
        queue.patch_legacy_allocation(row["id"], changes, conn=conn)
        enqueue(address, status=state, source=source, row=row, cursor=cur)
        return True


def dispatch_once():
    """归档旧待发送意图，保留本地证据，不调用已退役的报告接口。"""
    from core.runtime.execution_access import execution_support_allowed
    if not execution_support_allowed():
        return False
    event = _claim_next()
    if not event:
        return False
    _finish(event, local_only=True)
    return True


def worker_status():
    counts = queue.state_counts()
    return {**worker_runtime_status(), "counts": counts}


def _run_worker():
    while not _stop.is_set():
        try:
            if dispatch_once():
                continue
        except Exception as exc:
            logger.warning("邮箱使用证据归档暂不可用：%s", type(exc).__name__)
        _stop.wait(3)


def start_worker():
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _worker
    with _worker_lock:
        if _worker and _worker.is_alive():
            return False
        record_store.init()
        _stop.clear()
        _worker = threading.Thread(target=_run_worker, name="email-usage-reports", daemon=True)
        _worker.start()
        return True


def stop_worker(timeout: float = 3.0) -> bool:
    from core.runtime.periodic import StopBudget, join_stopped
    global _worker
    budget = StopBudget(timeout)
    _stop.set()
    if not _worker_lock.acquire(timeout=budget.remaining()):
        return False
    try:
        thread = _worker
    finally:
        _worker_lock.release()
    if not join_stopped(thread, budget):
        return False
    if not _worker_lock.acquire(timeout=budget.remaining()):
        return False
    try:
        if _worker is thread:
            _worker = None
        return not bool(_worker and _worker.is_alive())
    finally:
        _worker_lock.release()


def worker_runtime_status() -> dict:
    """Local lifecycle facts; readiness must not query outbox payloads."""
    with _worker_lock:
        thread = _worker
        alive = bool(thread and thread.is_alive())
        stopping = alive and _stop.is_set()
        return {"started": thread is not None, "alive": alive,
                "running": alive and not stopping, "idle": False,
                "stopping": stopping,
                "state": "stopping" if stopping else "running" if alive else "stopped"}
