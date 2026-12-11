"""运行中的停止、取消和取消状态。"""
from __future__ import annotations

import uuid
from contextlib import nullcontext
from typing import Any
from core.bulk_operations import execution as bulk_execution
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
    if conn is None:
        _schema.init_operation_schema()
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur, bulk_execution.fact_update(conn, int(run_id)):
        cur.execute(
            f"SELECT * FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
            (int(run_id),),
        )
        run = cur.fetchone()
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
        completed_sql = ", completed_at=now()" if target == "cancelled" else ""
        cur.execute(
            f"""
            UPDATE {_common._table('operation_runs')}
            SET status=%s, cancel_requested_at=COALESCE(cancel_requested_at, now()),
                cancel_reason=%s, heartbeat_at=now(){completed_sql}
            WHERE id=%s RETURNING *
            """,
            (target, _common._text(reason, 500), int(run_id)),
        )
        updated = dict(cur.fetchone())
        task_status = "cancelled" if target == "cancelled" else "cancelling"
        task_stage = "complete" if target == "cancelled" else "cancelling"
        cur.execute(
            f"""
            UPDATE {_common._table('operation_tasks')}
            SET status=%s, current_stage=%s, updated_at=now(),
                completed_at=CASE WHEN %s='cancelled' THEN now() ELSE completed_at END
            WHERE id=%s
            """,
            (task_status, task_stage, task_status, int(run["task_id"])),
        )
        cur.execute(
            f"UPDATE {_common._table('account_operation_leases')} SET cancel_requested_at=now() WHERE run_id=%s",
            (int(run_id),),
        )
        event_uuid = uuid.uuid4().hex
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_events')} (
                event_uuid, task_id, run_id, source_system, source_id,
                level, stage, event_type, message, detail
            ) VALUES (%s, %s, %s, %s, %s,
                      'WARNING', %s, 'run.cancel_requested', %s, %s::jsonb)
            """,
            (
                event_uuid, int(run["task_id"]), int(run_id),
                str(run.get("source_system") or "native_operations"), event_uuid,
                task_stage, _common._text(reason, 1400),
                _common._json({"previous_status": status, "status": target}),
            ),
        )
        if run.get("batch_id"):
            _projection._refresh_batches(cur, [int(run["batch_id"])])
        if target == "cancelled":
            from core.operations.diagnostics.adapters.control import control_observation
            from core.storage.operations.diagnostics import write_terminal_diagnostic_cur

            updated = write_terminal_diagnostic_cur(
                cur, run=updated, observation=control_observation(), legacy={},
            )
            bulk_execution.release_cancelled_refresh(conn, updated)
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
        params: list[Any] = [int(run_id)]
        token_clause = ""
        if cancellation_token:
            token_clause = " AND cancellation_token=%s"
            params.append(str(cancellation_token))
        cur.execute(
            f"""
            SELECT cancel_requested_at IS NOT NULL OR status IN ('cancelling','cancelled') AS requested
            FROM {_common._table('operation_runs')} WHERE id=%s{token_clause}
            """,
            params,
        )
        row = cur.fetchone()
        return not row or bool(row["requested"])
