"""批量任务受理与可恢复协调；真实执行仍由原任务网关负责。"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone

from core.accounts.query import AccountQueryError
from core.bulk_operations import submission
from core.bulk_operations.submission import _id, _validate_result_selection, catalog

logger = logging.getLogger(__name__)
_STOP = threading.Event()
_WAKE = threading.Event()
_LOCK = threading.RLock()
_OWNER_RETRY_LOCK = threading.Lock()
_OWNER_RETRY_IN_FLIGHT = 0
_THREADS: dict[str, threading.Thread] = {}
_STATUS: dict[str, dict] = {}
_OWNER = uuid.uuid4().hex
_LAST_MAINTENANCE = 0.0


def _store():
    from core.storage.operations import bulk
    return bulk


def _error(code: str, message: str, status=422, **detail):
    return _store().BulkError(code, message, status=status, detail=detail)


def create_selection(payload: dict, request_key: str) -> dict:
    return submission.create_selection(payload, request_key, get_store=_store, wake=wake, logger=logger)


def prepare_selection(item: dict) -> dict:
    return submission.prepare_selection(item, get_store=_store)


def create_batch(payload: dict, request_key: str) -> dict:
    return submission.create_batch(payload, request_key, get_store=_store, wake=wake)


def create_round(batch_id: int, payload: dict, request_key: str) -> dict:
    source = payload.get("source") or {"view": "current"}
    if not isinstance(source, Mapping) or set(source) - {"view", "round_id", "observed_summary_revision", "observed_target_count"} or source.get("view", "current") not in {"current", "round"}:
        raise _error("parameter_invalid", "重跑来源视图无效。")
    if source.get("view") == "round":
        _id(source.get("round_id"), "round_id")
    elif source.get("round_id") is not None:
        raise _error("parameter_invalid", "当前结果视图不能指定执行轮次。")
    if payload.get("retry_mode", "automatic") != "automatic":
        raise _error("parameter_invalid", "当前重跑方式仅支持 automatic。")
    selection = payload.get("selection") or {"kind": "result_filter", "states": ["failed"]}
    _validate_result_selection(selection)
    result = _store().create_round(batch_id, request_key=request_key, source=dict(source),
        selection=dict(selection), observed_summary_revision=source.get("observed_summary_revision"))
    wake()
    return result


def request_control(batch_id: int, payload: dict, request_key: str) -> dict:
    action = payload.get("action")
    if action not in {"cancel_not_started", "request_stop", "pause", "resume"}:
        raise _error("parameter_invalid", "不支持的批次控制动作。")
    scope = payload.get("scope") or {"kind": "batch"}
    if not isinstance(scope, Mapping) or set(scope) - {"kind", "round_id"} or scope.get("kind") not in {"batch", "round"}:
        raise _error("parameter_invalid", "控制范围无效。")
    round_id = _id(scope.get("round_id"), "round_id") if scope["kind"] == "round" else None
    if action in {"pause", "resume"} and scope["kind"] != "batch":
        raise _error("parameter_invalid", "暂停和继续仅支持整个批次。")
    if scope["kind"] == "batch" and scope.get("round_id") is not None:
        raise _error("parameter_invalid", "整批控制不能同时指定执行轮次。")
    revision = payload.get("expected_control_revision")
    if isinstance(revision, bool) or not isinstance(revision, int) or revision < 1:
        raise _error("parameter_invalid", "请提供有效的控制修订。")
    result = _store().request_control(batch_id, request_key=request_key, action=action,
        expected_control_revision=revision, round_id=round_id)
    wake()
    return result


def retry_managed_task(task_id: int, *, request_key: str | None = None) -> dict | None:
    """旧任务中心的人工重跑统一生成单目标新轮；非管理任务返回 None。"""
    from core.storage.operations import bulk_execution, store

    with store._connect() as conn:
        task = bulk_execution.retry_task_identity(conn, task_id)
        if not task:
            return None
        target_round_id = (task.get("run_data") or {}).get("bulk_target_round_id") or (task.get("data") or {}).get("bulk_target_round_id")
        if not target_round_id:
            return None
        target = bulk_execution.retry_target(conn, target_round_id)
        if not target:
            raise _error("managed_target_missing", "批量任务归属缺失，已保留原任务，请检查数据。", 409)
    result = create_round(int(target["batch_id"]), {"source": {"view": "current"},
        "selection": {"kind": "targets", "target_ids": [str(target["canonical_target_id"])]}},
        request_key or f"manual-task-retry:{uuid.uuid4().hex}")
    return {"ok": True, "accepted": True, "batch_id": str(target["batch_id"]),
            "round_id": str(result["id"]), "round_no": result["round_no"], "state": result["state"]}


def wake():
    _WAKE.set()


def _settle_controls(store) -> int:
    from core.runtime.execution_access import execution_owner_valid
    if not execution_owner_valid():
        return 0
    work = 0
    for item in store.claim_work("control", _OWNER, limit=1):
        if not execution_owner_valid():
            break
        store.settle_control(item["id"], owner_id=item.get("owner_id"), fence=item.get("fence"))
        work += 1
    return work


def run_once(kind: str) -> int:
    """单轮有界协调，测试/恢复均可调用，不发出任何领域网络请求。"""
    if kind not in {"selection", "expand"}:
        return _run_once(kind)

    from core.runtime.execution_access import execution_owner_valid
    if not execution_owner_valid():
        return 0
    global _OWNER_RETRY_IN_FLIGHT
    with _OWNER_RETRY_LOCK:
        _OWNER_RETRY_IN_FLIGHT += 1
    try:
        # _run_once 检查归属后才开始写入。先登记，避免暂停时漏掉已进入的协调工作。
        return _run_once(kind)
    finally:
        with _OWNER_RETRY_LOCK:
            _OWNER_RETRY_IN_FLIGHT -= 1


def idle_for_owner_retry() -> bool:
    with _OWNER_RETRY_LOCK:
        return _OWNER_RETRY_IN_FLIGHT == 0


def _run_once(kind: str) -> int:
    from core.runtime.execution_access import execution_allowed, execution_owner_valid
    if not execution_owner_valid():
        return 0
    if kind == "expand" and not execution_allowed():
        return 0
    store = _store()
    work = 0
    if kind == "selection":
        if not execution_allowed():
            return _settle_controls(store)
        from core.bulk_operations.execution import repair_pending_handoffs
        handoff_started = time.monotonic()
        work += repair_pending_handoffs(limit=50)
        handoff_ms = (time.monotonic() - handoff_started) * 1000
        if not execution_allowed():
            return work + _settle_controls(store)
        claim_started = time.monotonic()
        selections = store.claim_work("selection", _OWNER, limit=1)
        claim_ms = (time.monotonic() - claim_started) * 1000
        for item in selections:
            # 已存在的创建时间来自数据库，保留有符号差值以暴露时钟偏差。
            created_at = item.get("created_at")
            created_to_claim_ms = (
                round((datetime.now(timezone.utc) - created_at).total_seconds() * 1000) if created_at else "-"
            )
            logger.info("批次名单已领取 selection_id=%s fence=%s operation=%s "
                        "created_to_claim_ms=%s claim_ms=%.1f handoff_ms=%.1f",
                        item["id"], item.get("fence"), item["action_key"], created_to_claim_ms, claim_ms, handoff_ms)
            if not execution_allowed():
                logger.info("批次名单暂缓固定 selection_id=%s fence=%s reason=execution_not_admitted",
                            item["id"], item.get("fence"))
                break
            try:
                prepare_selection(item)
            except AccountQueryError:
                store.fail_selection(item["id"], error_code="query_invalid", owner_id=item.get("owner_id"), fence=item.get("fence"))
                raise
            except store.BulkError as exc:
                if exc.code not in {"lease_lost", "bulk_store_unavailable"} and (exc.status < 500 or exc.code in {"invalid_preflight_receipts", "adapter_contract_violation"}):
                    store.fail_selection(item["id"], error_code=exc.code, owner_id=item.get("owner_id"), fence=item.get("fence"))
                raise
            work += 1
        if not execution_allowed():
            return work + _settle_controls(store)
        for item in store.claim_work("round", _OWNER, limit=1):
            if not execution_allowed():
                break
            try:
                store.freeze_round(item["id"], owner_id=item.get("owner_id"), fence=item.get("fence"))
            except store.BulkError as exc:
                if exc.code not in {"lease_lost", "bulk_store_unavailable"} and (exc.status < 500 or exc.code in {"invalid_preflight_receipts", "adapter_contract_violation"}):
                    store.fail_round(item["id"], error_code=exc.code, owner_id=item.get("owner_id"), fence=item.get("fence"))
                raise
            work += 1
        work += _settle_controls(store)
        global _LAST_MAINTENANCE
        if execution_allowed() and time.monotonic() - _LAST_MAINTENANCE > 30:
            store.expire_selections(limit=100)
            _LAST_MAINTENANCE = time.monotonic()
    elif kind == "expand":
        from core.bulk_operations.adapters import submit_chunk
        for batch in store.list_active_batches(limit=20):
            if not execution_allowed():
                break
            result = store.process_batch(batch.get("batch_id", batch.get("id")), submit_chunk, limit=100)
            work += sum(int(result.get(key, 0)) for key in ("submitted", "not_executed", "materialized"))
    elif kind == "project":
        work = store.project_pending(limit=200)
    else:
        raise ValueError("不支持的协调任务类型")
    return work


def _loop(kind: str):
    while not _STOP.is_set():
        started = time.monotonic()
        try:
            count = run_once(kind)
            with _LOCK:
                _STATUS[kind] = {"last_success_at": time.time(), "last_cycle_seconds": time.monotonic() - started,
                                 "last_work_count": count, "error_code": None}
        except Exception as exc:
            logger.exception("批量协调暂不可用，已受理请求保留：worker=%s code=bulk_%s_cycle_failed", kind, kind)
            with _LOCK:
                _STATUS[kind] = {"last_error_at": time.time(), "error_code": f"bulk_{kind}_cycle_failed",
                                 "exception_type": type(exc).__name__}
            count = 0
        if not count:
            _WAKE.wait(1.0)
            _WAKE.clear()


def start_workers() -> bool:
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    with _LOCK:
        _store().init()
        _STOP.clear()
        started = False
        for kind in ("selection", "expand", "project"):
            if kind in _THREADS and _THREADS[kind].is_alive():
                continue
            thread = threading.Thread(target=_loop, args=(kind,), name=f"bulk-{kind}", daemon=True)
            _THREADS[kind] = thread
            thread.start()
            started = True
    return started


def stop_workers(timeout: float = 3.0) -> bool:
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _LOCK:
        _STOP.set()
        _WAKE.set()
        threads = tuple(_THREADS.values())
    for thread in threads:
        if thread is not threading.current_thread():
            thread.join(max(0.0, deadline - time.monotonic()))
    with _LOCK:
        return not any(thread.is_alive() for thread in _THREADS.values())


def worker_status() -> dict:
    with _LOCK:
        alive = set(_THREADS) == {"selection", "expand", "project"} and all(t.is_alive() for t in _THREADS.values())
        return {"started": bool(_THREADS), "running": alive, "alive": alive,
                "workers": {kind: {"alive": thread.is_alive(), **_STATUS.get(kind, {})} for kind, thread in _THREADS.items()}}
