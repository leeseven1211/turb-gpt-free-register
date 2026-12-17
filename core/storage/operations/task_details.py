"""按固定任务、批次、来源及回执读取。"""
from __future__ import annotations

from typing import Any, Iterable
from core.storage.orm.array_predicates import array_member
from core.operations import account_receipts
from core.operations.stages import flow_for
from core.storage.operations import common as _common, schema as _schema
from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)
from core.storage.operations.task_read_page import (
    _attach_plan_failure_summaries,
)
from sqlalchemy import BigInteger, case, cast, extract, func, literal_column, or_, select
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationEvent as Event
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import by_id, columns, first, rows
from core.storage.orm.operation_runtime_entities import OperationBatchItem, OperationResource
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue, OperationProjectionRequest as Request
from sqlalchemy.orm import aliased
from core.storage.orm.operation_compatibility import run_query


def list_batches(*, limit: int = 50, team_id: int | None = None) -> list[dict]:
    batch = aliased(Batch, name="b")
    queue = aliased(Queue, name="q")
    task = aliased(Task, name="t")
    lag = case((queue.requested_at.is_(None), None), else_=cast(func.greatest(0,
        extract("epoch", func.coalesce(queue.completed_at, func.now()) - queue.requested_at) * 1000), BigInteger))
    pending = select(func.min(Request.requested_at)).where(Request.batch_id == batch.id).correlate(batch)
    statement = select(*columns(batch), pending.scalar_subquery().label("pending_since"),
        func.now().label("observed_at"), queue.status.label("projection_queue_status"), queue.attempts.label("projection_queue_attempts"),
        case((queue.status == "failed", queue.available_at), else_=None).label("projection_queue_next_retry_at"),
        queue.last_error.label("projection_queue_error"), lag.label("projection_lag_ms")).outerjoin(queue, queue.batch_id == batch.id)
    if team_id is not None:
        linked = select(OperationBatchItem.id).where(OperationBatchItem.batch_id == batch.id,
            OperationBatchItem.task_id == task.id).correlate(batch, task).exists()
        visible = select(task.id).where(task.team_id == int(team_id), literal_column("t.task_deleted_by_user").is_(False),
            or_(task.batch_id == batch.id, linked)).exists()
        statement = statement.where(visible)
    statement = statement.order_by(batch.created_at.desc(), batch.id.desc()).limit(max(1, min(200, int(limit or 50))))
    with _task_read_connection() as conn:
        selected = rows(conn, statement)
        batches = []
        for raw in selected:
            since, now = raw.pop("pending_since"), raw.pop("observed_at")
            # 同批请求与任务同事务提交。合并前也应提示调用方继续轮询，已有失败仍保留退避信息。
            if since is not None and raw["projection_status"] in {None, "synced", "succeeded"}:
                raw.update(projection_status="queued", projection_queue_status="queued",
                           projection_requested_at=since, projection_lag_ms=max(0, round((now-since).total_seconds()*1000)))
            batch = _common._row(dict(raw)) or {}
            projection_status = str(batch.get("projection_status") or "synced")
            batch["projection_delayed"] = projection_status not in {"synced", "succeeded"}
            batches.append(batch)
        return batches


def get_task_types(task_ids: Iterable[int]) -> dict[int, str]:
    """批量读取未隐藏任务的类型，不加载任务详情或账号信息。"""
    normalized: set[int] = set()
    for value in task_ids or ():
        try:
            task_id = int(value)
        except (TypeError, ValueError, OverflowError):
            continue
        if task_id > 0:
            normalized.add(task_id)
    if not normalized:
        return {}

    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        selected = rows(conn, select(Task.id, Task.task_type).where(
            array_member(Task.id, sorted(normalized)), func.lower(func.coalesce(Task.data["deleted_by_user"].astext, "")) != "true",
        ))
        return {
            int(row["id"]): str(row.get("task_type") or "")
            for row in selected
        }


def get_run_task_links(run_ids: Iterable[int]) -> dict[int, dict[str, Any]]:
    """批量读取可见运行的任务归属，不返回账号凭据或任务详情。"""
    normalized: set[int] = set()
    for value in run_ids or ():
        try:
            run_id = int(value)
        except (TypeError, ValueError, OverflowError):
            continue
        if run_id > 0:
            normalized.add(run_id)
    if not normalized:
        return {}
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        selected = rows(conn, select(Run.id.label("run_id"), Task.id.label("task_id"), Task.task_type, Task.account_id).join(
            Task, Task.id == Run.task_id,
        ).where(array_member(Run.id, sorted(normalized)), func.lower(func.coalesce(Task.data["deleted_by_user"].astext, "")) != "true"))
        return {int(row["run_id"]): row for row in selected}


def get_task(task_id: int, *, include_events: bool = True, for_display: bool = False) -> dict | None:
    """读取已保存结果；公开展示选最新 Run，内部动作仍选当前活动 Run。"""
    with _task_read_connection() as conn, conn.cursor() as cur:
        task = first(conn, select(*columns(Task), Batch.batch_uuid, Batch.title.label("batch_title"), Batch.batch_type).outerjoin(
            Batch, Batch.id == Task.batch_id,
        ).where(Task.id == int(task_id)))
        if not task or _common._task_is_user_deleted(dict(task)):
            return None
        statement, rr, _ = run_query()
        runs = [apply_read_state(_common._normalize_compatibility_run(_common._row(row) or {}))
                for row in rows(conn, statement.where(rr.task_id == int(task_id)).order_by(rr.run_no, rr.id))]
        events: list[dict] = []
        if include_events:
            selected = rows(conn, select(*columns(Event), Run.run_no).outerjoin(Run, Run.id == Event.run_id).where(
                Event.task_id == int(task_id),
            ).order_by(Event.created_at, Event.id))
            events = [_common._normalize_compatibility_event(_common._read_event(row)) for row in selected]
            events.sort(key=_common._event_time_sort_key)
        resources = [_common._row(row) or {} for row in rows(conn, select(*columns(OperationResource)).join(
            Run, Run.id == OperationResource.run_id,
        ).where(Run.task_id == int(task_id)).order_by(OperationResource.acquired_at, OperationResource.id))]
        attempt = None
        if task.get("attempt_id"):
            # 注册事实迁移可追加列，旧 operation-only schema 仍需保留原详情形状。
            cur.execute(f"SELECT * FROM {_common._table('registration_attempts')} WHERE id=%s", (int(task["attempt_id"]),))
            raw_attempt = cur.fetchone()
            attempt = _common._row(dict(raw_attempt)) if raw_attempt else None
        parent = None
        if task.get("parent_task_id"):
            raw_parent = first(conn, select(Task.id, Task.task_uuid, Task.task_type, Task.status, Task.target_status).where(
                Task.id == int(task["parent_task_id"]),
            ))
            parent = _common._row(dict(raw_parent)) if raw_parent else None
        if task.get("task_type") == "plan_check":
            for run in runs:
                run["task_type"] = "plan_check"
            _attach_plan_failure_summaries(runs, conn=conn, run_rows=True)
        from core.storage.operations.team_wait_reads import attach_team_waiting_reason
        attach_team_waiting_reason(runs, conn=conn, run_rows=True)
    result = _common._row(dict(task)) or {}
    selected_run = _common._select_latest_run(runs) if for_display else _common._select_current_run(runs)
    _common._apply_current_run_projection(result, selected_run)
    result.update({
        "runs": runs,
        "events": events,
        "resources": resources,
        "attempt": attempt,
        "parent": parent,
        "flow": flow_for(result.get("task_type"), selected_run),
    })
    with _common._connect() as conn:
        _common._attach_admission_wait(runs, conn=conn, run_rows=True)
        _common._attach_admission_wait([result], conn=conn)
        if result.get("source_system") == "team_management":
            result["waiting_reason"] = selected_run.get("waiting_reason") if selected_run else None
        bulk_execution.attach_context(bulk_fact_work(conn), runs, run_rows=True)
        bulk_execution.attach_context(bulk_fact_work(conn), [result])
    return result


def get_action_tasks_many(task_ids: list[int]) -> dict[int, dict]:
    from core.storage.operations import bulk_facts

    with _task_read_connection() as conn:
        return bulk_facts.get_action_tasks_many(task_ids, conn=conn)


def get_managed_retry_targets(target_round_ids: list[int]) -> dict[int, dict]:
    from core.storage.operations import bulk_facts

    with _task_read_connection() as conn:
        return bulk_facts.get_managed_retry_targets(target_round_ids, conn=conn)


def find_task_by_source(
    source_system: str, source_id: str, *, include_runs: bool = False,
) -> dict | None:
    """按任务来源查找；显式兼容已迁到 Run 的执行来源。"""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        raw = first(conn, select(*columns(Task)).where(Task.source_system == str(source_system), Task.source_id == str(source_id)))
        if raw is None and include_runs:
            raw = first(conn, select(*columns(Task)).join(Run, Run.task_id == Task.id).where(
                Run.source_system == str(source_system), Run.source_id == str(source_id),
            ).order_by(Run.id.desc()).limit(1))
        return _common._row(dict(raw)) if raw else None


def find_account_request_receipts(request_key: str) -> list[dict[str, str]]:
    """读取已持久化的任务和初次执行编号，回执查询不创建或重跑任务。"""
    prefix = account_receipts.source_prefix(request_key)
    with _task_read_connection() as conn, conn.cursor() as cur:
        selected = rows(conn, select(Task.id.label("task_id"), Run.id.label("run_id")).join(
            Run, (Run.task_id == Task.id) & (Run.run_no == 1),
        ).where(Task.source_system == "native_operations", Task.source_id >= prefix,
                Task.source_id < account_receipts.source_prefix_end(request_key), func.starts_with(Task.source_id, prefix + ":"),
                func.lower(func.coalesce(Task.data["deleted_by_user"].astext, "")) != "true").order_by(Task.id))
        return [{"task_id": str(row["task_id"]), "run_id": str(row["run_id"])} for row in selected]
