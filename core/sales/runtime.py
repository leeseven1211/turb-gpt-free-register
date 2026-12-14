"""销售任务 handler 与持久任务生产器。"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import datetime, timezone

from core.operations import task_gateway
from core.operations.diagnostics.adapters import commerce
from core.operations.phase_reporting import report_phase
from core.runtime.periodic import PeriodicThread, execution_allowed
from core.storage.sales.work_unit import sales_scope
from core.storage.operations import store as operations

from . import jobs, service, store
from .errors import SalesError

logger = logging.getLogger(__name__)
_PRODUCER = PeriodicThread("sales-sync-producer")
_POLL_SECONDS = 5
_RECOVERY_BATCH_SIZE = 100
_RECOVERY_RETRY_SECONDS = 60


def _check_payload_owner(payload):
    if payload.get("shop_id") is not None:
        service.require_shop(
            payload["shop_id"],
            allow_archived=bool(payload.get("archive_only") and payload.get("action") != "list"),
        )
    elif not (payload.get("archive_only") and payload.get("owner_id") == service.require_executor()):
        raise SalesError("shop_executor_mismatch", "当前执行端无权操作此销售任务", 403)


def _set_listing_paused(payload, *, paused, conn):
    if payload.get("action") != "list":
        return
    shop = service.require_shop(payload["shop_id"], conn=conn)
    service._same_shop(shop, conn=conn)
    before, after = ("pending", "paused") if paused else ("paused", "pending")
    event = "listing_paused" if paused else "listing_resumed"
    for item_id in sorted(jobs.item_ids(payload)):
        item = conn.get_item(item_id, private=True, for_update=True)
        if (item and item["sync_status"] == before and item["shop_id"] == shop["id"]
                and item["product_id"] == payload["product_id"] and item["fingerprint"]):
            conn.patch_item(item_id, {"sync_status": after}, event=event)


def _retry(task):
    payload = task.get("data") or {}
    try:
        _check_payload_owner(payload)
        if payload.get("action") != "list":
            return task_gateway.default_operation_retry(task)
        with sales_scope() as conn:
            run = conn.retry_runtime_task(task["id"])
            _set_listing_paused(payload, paused=False, conn=conn)
    except SalesError as error:
        return {"accepted": False, "error_code": error.code, "error": str(error)}
    except (LookupError, ValueError) as error:
        return {"accepted": False, "error_code": "sales_task_retry_failed", "error": str(error)}
    task_gateway.notify_dispatch()
    return {"accepted": True, "task_id": task["id"], "run_id": run["id"], "status": "queued"}


def _stop(task, *, force=False):
    payload = task.get("data") or {}
    try:
        _check_payload_owner(payload)
        if payload.get("action") != "list":
            action = task_gateway.default_operation_terminate if force else task_gateway.default_operation_cancel
            return action(task)
        active = next((run for run in reversed(task.get("runs") or [])
                       if run["status"] in {"queued", "running", "cancelling", "settling", "waiting"}), None)
        if active is None:
            return {"ok": True, "running": False, "state": "empty", "message": "任务没有活跃执行"}
        run_id = active["id"]
        with sales_scope() as conn:
            run = conn.request_run_cancel(
                run_id, reason="用户暂停销售上架",
                expected_status=task.get("_expected_run_status") or active["status"],
            )
            if run.get("cancel_skipped"):
                return {"ok": False, "state": run["status"], "message": run["message"]}
            _set_listing_paused(payload, paused=True, conn=conn)
        if force and run["status"] == "cancelling":
            run = operations.terminate_run(run_id, reason="用户终止销售上架")
    except SalesError as error:
        return {"ok": False, "error_code": error.code, "error": str(error)}
    except LookupError:
        return {"ok": False, "error_code": "sales_task_not_found", "error": "销售任务不存在"}
    task_gateway.notify_dispatch()
    state = run["status"]
    return {"ok": True, "run_id": run_id, "running": state == "cancelling", "state": state,
            "message": "已暂停上架，原目标和交付资料可供手动重跑"}


def _cancel(task):
    return _stop(task)


def _terminate(task):
    return _stop(task, force=True)


def register_actions():
    task_gateway.register_operation_actions(
        jobs.TASK_TYPE, retry_handler=_retry, cancel_handler=_cancel, terminate_handler=_terminate,
    )


def _capacity_keys(run):
    payload = run.get("data") or {}
    shop_id = payload.get("shop_id")
    return {f"shop:{shop_id}": 1} if shop_id is not None else {"manual-archive": 1}


def register_handler():
    task_gateway.register_operation_handler(
        jobs.TASK_TYPE, _execute, config_allowlist=(), retry_handler=_retry, cancel_handler=_cancel,
        terminate_handler=_terminate,
        dispatch_capacity_key=_capacity_keys, dispatch_capacity_limit=lambda _key: 1,
    )


def _execute(context):
    payload = context.run.get("data") or {}
    action = payload.get("action")
    selected = jobs.item_ids(payload)
    notes = {}
    with jobs.execution(context, diagnostic=notes):
        try:
            _check_payload_owner(payload)
            if action == "list":
                context.report(stage="sales_listing", state="running", message="回读店铺库存并核对原上架意图")
                if selected:
                    result = service.execute_listing(payload["shop_id"], payload["product_id"], selected)
                else:
                    result = service._summary([])
                preflight = jobs.unpack_result(payload.get("preflight") or {})
                rejected = [item for item in preflight.get("items", []) if item["error_code"]]
                if rejected:
                    archive_error = result.get("error_code"), result.get("error_message")
                    result = service._summary(sorted(result["items"] + rejected, key=lambda row: row["id"]),
                                              archived_count=result.get("archived_count", 0),
                                              archive_failed_count=result.get("archive_failed_count", 0))
                    if not result.get("error_code") and archive_error[0]:
                        result.update(error_code=archive_error[0], error_message=archive_error[1])
            elif action == "sync" and payload.get("archive_only"):
                context.report(stage="sales_archive", state="running", message="确认来源账号归档状态")
                result = service.process_archives(item_ids=selected)
            elif action == "sync":
                context.report(stage="sales_sync", state="running", message="读取店铺商品、库存和订单")
                result = service.execute_sync(payload["shop_id"])
            else:
                raise SalesError("sales_task_action_invalid", "销售任务操作类型无效")
        except SalesError as error:
            if not notes.get("blocking"):
                jobs.diagnostic_issue(error, operation="sales_preflight", stage=_stage(payload))
            report_phase(context.report, stage=_stage(payload), state="failed", message="销售操作前置检查或执行被拒绝",
                         detail={"error_code": error.code})
            return task_gateway.OperationResult.failed(str(error), {
                "error_code": error.code, "cause_code": error.code, "error_message": str(error),
                "failure_stage": _stage(payload),
            }, diagnostic=_diagnostic(notes, failed=True))
    if result["failed_count"] or result.get("archive_failed_count"):
        report_phase(context.report, stage=_stage(payload), state="failed", message="销售操作存在未完成项目",
                     detail={"failed_count": result["failed_count"], "archive_failed_count": result.get("archive_failed_count", 0)})
        result["failure_stage"] = "sales_archive" if not result["failed_count"] else _stage(payload)
        result["cause_code"] = result["error_code"]
        message = result["error_message"]
        status = "partial_success" if result["success_count"] else "failed"
        return task_gateway.OperationResult(status, jobs.pack_result(result), message, message,
                                           diagnostic=_diagnostic(notes, failed=True, result=result))
    report_phase(context.report, stage=_stage(payload), state="success", message="本次销售操作的处理回执已确认")
    return task_gateway.OperationResult.success(jobs.pack_result(result), message="销售任务处理完成",
                                                diagnostic=_diagnostic(notes))


def _diagnostic(notes, *, failed=False, result=None):
    blocking = notes.get("blocking", [])
    cleanup = notes.get("cleanup", [])
    issues = list(notes.get("issue", []))
    primary = None
    if failed:
        if blocking:
            primary, *additional = blocking
            issues.extend(additional)
        elif cleanup and result and not result["failed_count"]:
            primary, *cleanup = cleanup
        elif result and result.get("error_code"):
            stage = result["failure_stage"]
            operation = {"sales_sync": "sales_history_save", "sales_archive": "sales_source_archive"}.get(stage, "sales_preflight")
            primary = commerce.sale_issue(result["error_code"], stage=stage, operation=operation)
    related = [commerce.related_cause(issue, "cleanup") for issue in cleanup]
    related.extend(commerce.related_cause(issue, "recovered") for issue in notes.get("recovered", []))
    actions = notes.get("actions", {})
    return commerce.observation(primary=primary, issues=issues, related=related, actions=actions.values()) if primary or issues or related or actions else None


def _stage(payload):
    if payload.get("action") == "list":
        return "sales_listing"
    return "sales_archive" if payload.get("archive_only") else "sales_sync"


def _periodic_loop():
    last_submitted = {}
    while not _PRODUCER.stop_event.is_set():
        if execution_allowed() and service.executor_id():
            _PRODUCER.work_started()
            try:
                enqueue_recoveries()
                if not _PRODUCER.stop_event.is_set() and execution_allowed():
                    _enqueue_periodic_syncs(last_submitted)
            except SalesError as error:
                _PRODUCER.record_error(error.code)
                logger.warning("销售任务调度失败，错误分类 %s", error.code)
            except Exception as error:
                _PRODUCER.record_error("sales_scheduler_storage_failed")
                logger.warning("销售任务调度无法读取或写入任务库，异常类型 %s", type(error).__name__)
            finally:
                _PRODUCER.work_finished()
        if _PRODUCER.stop_event.wait(_POLL_SECONDS):
            return


def start_periodic_sync():
    return _PRODUCER.start(_periodic_loop)


def stop_periodic_sync(timeout=2.0):
    return _PRODUCER.stop(timeout)


def periodic_sync_status():
    return _PRODUCER.status(enabled=bool(service.executor_id()))

from .runtime_producer import (
    _lock_owned_shops as _lock_owned_shops,
    enqueue_recoveries as enqueue_recoveries,
    _recoverable_items as _recoverable_items,
    _due as _due,
    _enqueue_periodic_syncs as _enqueue_periodic_syncs,
)
