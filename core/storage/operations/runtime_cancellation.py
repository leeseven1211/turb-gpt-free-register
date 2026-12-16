"""运行中的停止、取消和取消状态。"""
from __future__ import annotations
from sqlalchemy import func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease

import uuid
from contextlib import nullcontext
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations.bulk_control_work import cancel_connection
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection as _projection


def request_run_cancel(
    run_id: int,
    *,
    reason: str = "用户手动停止",
    expected_status: str | None = None,
    conn=None,
) -> dict:
    """协作式取消：排队任务立即取消；运行任务进入 cancelling 等待检查点收口。"""
    conn = cancel_connection(conn)
    if conn is None:
        _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        work = bulk_fact_work(conn)
        managed = bulk_execution.lock_run(work, int(run_id))
        entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == int(run_id)).with_for_update())
        run = entity_row
        if not run:
            raise LookupError("执行实例不存在")
        status = str(run.get("status") or "")
        if expected_status and status != str(expected_status):
            return {
                "id": int(run["id"]),
                "task_id": int(run["task_id"]),
                "status": status,
                "state": status,
                "cancel_skipped": True,
                "message": "任务状态已变化，请刷新后重试",
            }
        if status in _common._TERMINAL_STATUSES:
            return _common._row(dict(run)) or {}
        target = "cancelled" if status == "queued" else "cancelling"
        values = {'status': target, 'cancel_requested_at': func.coalesce(Run.cancel_requested_at, func.now()),
                  'cancel_reason': _common._text(reason, 500), 'heartbeat_at': func.now()}
        if target == 'cancelled':
            values['completed_at'] = func.now()
        entity_row = entities.first(conn, update(Run).where(Run.id == int(run_id)).values(**values).returning(
            *entities.columns(Run)))
        updated = dict(entity_row)
        task_status = "cancelled" if target == "cancelled" else "cancelling"
        task_stage = "complete" if target == "cancelled" else "cancelling"
        entities.change(conn, update(Task).where(Task.id == int(run["task_id"])).values(
            status=task_status, current_stage=task_stage, updated_at=func.now(),
            completed_at=func.now() if task_status == 'cancelled' else Task.completed_at))
        entities.change(conn, update(Lease).where(Lease.run_id == int(run_id)).values(cancel_requested_at=func.now()))
        event_uuid = uuid.uuid4().hex
        entities.change(conn, insert(Event).values(event_uuid=event_uuid, task_id=int(run["task_id"]),
            run_id=int(run_id), source_system=str(run.get("source_system") or "native_operations"), source_id=event_uuid,
            level='WARNING', stage=task_stage, event_type='run.cancel_requested', message=_common._text(reason, 1400),
            detail=entities.payload({"previous_status": status, "status": target})))
        if run.get("batch_id"):
            _projection._refresh_batches(cur, [int(run["batch_id"])])
        if target == "cancelled":
            from core.operations.diagnostics.adapters.control import control_observation
            from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

            updated = write_terminal_diagnostic_cur(
                cur, run=updated, observation=control_observation(), legacy={},
            )
            bulk_execution.release_cancelled_refresh(work, updated)
        if managed and bulk_execution.cancellation_changed(run, status=target, reason=updated["cancel_reason"]):
            bulk_execution.changed(work, managed)
        return _common._row(updated) or {}


def terminate_run(run_id: int, *, reason: str = "用户手动终止任务") -> dict:
    """强制收口一个活动 Run；排队任务按取消处理，运行任务按终止处理。

    这里不会尝试杀掉进程内线程或外部浏览器。终态写入仍由 ``finish_run``
    统一执行，因此远端写入 checkpoint、资源对账、lease 清理和父任务收口
    与 worker 正常结束时保持同一套安全规则。
    """
    from core.storage.operations import runtime

    safe_reason = _common._text(reason, 500).strip() or "用户手动终止任务"
    from core.operations.diagnostics.adapters.control import control_observation

    return runtime.finish_run(
        int(run_id),
        status="stopped",
        message=safe_reason,
        result_summary={
            "termination": "manual",
            "forced": True,
            "cancel_reason": safe_reason,
        },
        force_terminate=True,
        diagnostic=control_observation(),
    )


def is_run_cancel_requested(run_id: int, cancellation_token: str = "") -> bool:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        statement = select(or_(Run.cancel_requested_at.is_not(None), Run.status.in_(['cancelling', 'cancelled'])).label(
            'requested')).where(Run.id == int(run_id))
        if cancellation_token:
            statement = statement.where(Run.cancellation_token == str(cancellation_token))
        entity_row = entities.first(conn, statement)
        row = entity_row
        return not row or bool(row["requested"])
