"""按固定任务、批次、来源及回执读取。"""
from __future__ import annotations

from typing import Any, Iterable
from core.operations import account_receipts
from core.operations.stages import flow_for
from core.storage.operations import common as _common, schema as _schema
from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)
from core.storage.operations.task_read_page import (
    _attach_plan_failure_summaries,
)


def list_batches(*, limit: int = 50, team_id: int | None = None) -> list[dict]:
    clause = ""
    params = []
    if team_id is not None:
        clause = (
            f"WHERE EXISTS (SELECT 1 FROM {_common._table('operation_tasks')} t "
            "WHERE t.team_id=%s AND t.task_deleted_by_user IS FALSE AND "
            f"(t.batch_id=b.id OR EXISTS (SELECT 1 FROM {_common._table('operation_batch_items')} item "
            "WHERE item.batch_id=b.id AND item.task_id=t.id)))"
        )
        params.append(int(team_id))
    params.append(max(1, min(200, int(limit or 50))))
    with _task_read_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT b.*, q.status AS projection_queue_status,
                   q.attempts AS projection_queue_attempts,
                   CASE WHEN q.status='failed' THEN q.available_at ELSE NULL END AS projection_queue_next_retry_at,
                   q.last_error AS projection_queue_error,
                   CASE WHEN q.requested_at IS NULL THEN NULL
                        ELSE GREATEST(0, EXTRACT(EPOCH FROM (COALESCE(q.completed_at, now()) - q.requested_at)) * 1000)::BIGINT
                   END AS projection_lag_ms
            FROM {_common._table('operation_batches')} b
            LEFT JOIN {_common._table('operation_projection_queue')} q ON q.batch_id=b.id
            {clause}
            ORDER BY b.created_at DESC, b.id DESC LIMIT %s
            """,
            params,
        )
        batches = []
        for raw in cur.fetchall():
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
        cur.execute(
            f"""
            SELECT id, task_type
            FROM {_common._table('operation_tasks')}
            WHERE id=ANY(%s)
              AND lower(COALESCE(data->>'deleted_by_user', '')) <> 'true'
            """,
            (sorted(normalized),),
        )
        return {
            int(row["id"]): str(row.get("task_type") or "")
            for row in cur.fetchall()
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
        cur.execute(
            f"""
            SELECT r.id AS run_id, t.id AS task_id, t.task_type, t.account_id
            FROM {_common._table('operation_runs')} r
            JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.id=ANY(%s)
              AND lower(COALESCE(t.data->>'deleted_by_user', '')) <> 'true'
            """,
            (sorted(normalized),),
        )
        return {int(row["run_id"]): dict(row) for row in cur.fetchall()}


def get_task(task_id: int, *, include_events: bool = True, for_display: bool = False) -> dict | None:
    """读取已保存结果；公开展示选最新 Run，内部动作仍选当前活动 Run。"""
    with _task_read_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT t.*, b.batch_uuid, b.title AS batch_title, b.batch_type
            FROM {_common._table('operation_tasks')} t
            LEFT JOIN {_common._table('operation_batches')} b ON b.id=t.batch_id
            WHERE t.id=%s
            """,
            (int(task_id),),
        )
        task = cur.fetchone()
        if not task or _common._task_is_user_deleted(dict(task)):
            return None
        cur.execute(
            f"SELECT rr.*, {stored_diagnostic_sql(run_alias='rr')} AS diagnostic_check, {_common._compatibility_run_projection_sql()} "
            f"FROM {_common._table('operation_runs')} rr {_common._compatibility_run_joins_sql()} "
            f"WHERE rr.task_id=%s ORDER BY rr.run_no, rr.id",
            (int(task_id),),
        )
        runs = [apply_read_state(_common._normalize_compatibility_run(_common._row(dict(row)) or {})) for row in cur.fetchall()]
        events: list[dict] = []
        if include_events:
            cur.execute(
                f"""
                SELECT e.*, r.run_no
                FROM {_common._table('operation_events')} e
                LEFT JOIN {_common._table('operation_runs')} r ON r.id=e.run_id
                WHERE e.task_id=%s ORDER BY e.created_at, e.id
                """,
                (int(task_id),),
            )
            events = [_common._normalize_compatibility_event(_common._read_event(dict(row))) for row in cur.fetchall()]
            events.sort(key=_common._event_time_sort_key)
        cur.execute(
            f"""
            SELECT resource.*
            FROM {_common._table('operation_resources')} resource
            JOIN {_common._table('operation_runs')} run ON run.id=resource.run_id
            WHERE run.task_id=%s ORDER BY resource.acquired_at, resource.id
            """,
            (int(task_id),),
        )
        resources = [_common._row(dict(row)) or {} for row in cur.fetchall()]
        attempt = None
        if task.get("attempt_id"):
            cur.execute(f"SELECT * FROM {_common._table('registration_attempts')} WHERE id=%s", (int(task["attempt_id"]),))
            raw_attempt = cur.fetchone()
            attempt = _common._row(dict(raw_attempt)) if raw_attempt else None
        parent = None
        if task.get("parent_task_id"):
            cur.execute(
                f"SELECT id, task_uuid, task_type, status, target_status FROM {_common._table('operation_tasks')} WHERE id=%s",
                (int(task["parent_task_id"]),),
            )
            raw_parent = cur.fetchone()
            parent = _common._row(dict(raw_parent)) if raw_parent else None
        if task.get("task_type") == "plan_check":
            for run in runs:
                run["task_type"] = "plan_check"
            _attach_plan_failure_summaries(runs, conn=conn, run_rows=True)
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
        bulk_execution.attach_context(conn, runs, run_rows=True)
        bulk_execution.attach_context(conn, [result])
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
        cur.execute(
            f"SELECT * FROM {_common._table('operation_tasks')} WHERE source_system=%s AND source_id=%s",
            (str(source_system), str(source_id)),
        )
        raw = cur.fetchone()
        if raw is None and include_runs:
            cur.execute(
                f"SELECT t.* FROM {_common._table('operation_tasks')} t "
                f"JOIN {_common._table('operation_runs')} r ON r.task_id=t.id "
                "WHERE r.source_system=%s AND r.source_id=%s ORDER BY r.id DESC LIMIT 1",
                (str(source_system), str(source_id)),
            )
            raw = cur.fetchone()
        return _common._row(dict(raw)) if raw else None


def find_account_request_receipts(request_key: str) -> list[dict[str, str]]:
    """读取已持久化的任务和初次执行编号，回执查询不创建或重跑任务。"""
    prefix = account_receipts.source_prefix(request_key)
    with _task_read_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT task.id AS task_id, run.id AS run_id
            FROM {_common._table('operation_tasks')} task
            JOIN {_common._table('operation_runs')} run ON run.task_id=task.id AND run.run_no=1
            WHERE task.source_system='native_operations'
              AND task.source_id >= %s AND task.source_id < %s
              AND starts_with(task.source_id, %s)
              AND lower(COALESCE(task.data->>'deleted_by_user', '')) <> 'true'
            ORDER BY task.id
            """,
            (prefix, account_receipts.source_prefix_end(request_key), prefix + ":"),
        )
        return [{"task_id": str(row["task_id"]), "run_id": str(row["run_id"])} for row in cur.fetchall()]
