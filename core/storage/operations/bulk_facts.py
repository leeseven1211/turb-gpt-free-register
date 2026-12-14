"""批量读取和变更任务中心的任务、执行实例及目标轮次。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, func, cast
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationTask as Task
from sqlalchemy.dialects.postgresql import JSONB

import json
import uuid
from collections.abc import Iterable
from typing import Any

from core.storage.operations import common, projection, schema
from core.storage.operations.projection_registration_run import (
    _project_cancelled_registration_jobs as _project_cancelled_registration_jobs,
)
from core.storage.registration.job_deletion import (
    delete_registration_jobs_many as delete_registration_jobs_many,
)
from core.storage.registration.job_status import (
    cancel_pending_jobs_many as cancel_pending_jobs_many,
)


def delete_tasks_many(task_ids: Iterable[int]) -> dict[str, Any]:
    """隐藏已结束的任务，保留原始 Run 和事件。"""
    normalized = []
    for raw_id in task_ids:
        try:
            task_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        if 0 < task_id <= 2**63 - 1 and task_id not in normalized:
            normalized.append(task_id)
        if len(normalized) == 100:
            break

    deleted = []
    skipped = []
    if normalized:
        schema.init_operation_schema()
        with common._connect() as conn, conn.cursor() as cur:
            active = (
                _mapped.select(_mapped.Run.id)
                .where(_mapped.Run.task_id == Task.id, _mapped.Run.status.in_(common._ACTIVE_RUN_STATUSES))
                .exists()
            )
            result = orm.execute(
                cur,
                select(Task.id, Task.status, Task.data, active.label("has_active_run"))
                .where(array_member(Task.id, normalized))
                .order_by(Task.id)
                .with_for_update(of=Task),
            )
            rows = {row["id"]: row for row in result.fetchall()}
            eligible = []
            for task_id in normalized:
                row = rows.get(task_id)
                if not row:
                    error = "任务不存在"
                elif common._task_is_user_deleted(row):
                    error = "任务已删除"
                elif (
                    row["has_active_run"]
                    or str(row["status"] or "").strip().lower() in common._ACTIVE_RUN_STATUSES
                ):
                    error = "任务仍在执行，不能删除"
                else:
                    eligible.append(task_id)
                    continue
                skipped.append({"task_id": task_id, "error": error})
            if eligible:
                orm.execute(
                    cur,
                    update(Task)
                    .values(
                        data=func.coalesce(Task.data, cast({}, JSONB)).op("||")(
                            func.jsonb_build_object("deleted_by_user", True, "deleted_at", func.now())
                        ),
                        updated_at=func.now(),
                    )
                    .where(array_member(Task.id, eligible)),
                )
                deleted.extend(eligible)
    return {
        "deleted": deleted,
        "deleted_count": len(deleted),
        "skipped": skipped,
        "skipped_count": len(skipped),
    }


def request_cancel_runs_many(run_reasons: dict[int, str]) -> dict[int, str | None]:
    """取消仍是当前执行且未开始的普通 Run，返回各 Run 的跳过原因。"""
    if not run_reasons:
        return {}
    schema.init_operation_schema()
    ids = sorted(run_reasons)
    runs = common._table("operation_runs")
    tasks = common._table("operation_tasks")
    with common._connect() as conn, conn.cursor() as cur:
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Run.id, _mapped.Run.task_id, _mapped.Run.status)
            .where(_mapped.any_values(_mapped.Run.id, ids))
            .order_by(_mapped.Run.id)
            .with_for_update(),
        )
        selected = {row["id"]: row for row in _mapped_result.fetchall()}
        if not selected:
            return dict.fromkeys(ids, "执行实例不存在")
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Task.id)
            .where(_mapped.any_values(_mapped.Task.id, sorted({row["task_id"] for row in selected.values()})))
            .order_by(_mapped.Task.id)
            .with_for_update(),
        )
        candidates = [
            {
                "id": run_id,
                "reason": common._text(reason, 500),
                "message": common._text(reason, 1400),
                "event_uuid": uuid.uuid4().hex,
            }
            for run_id, reason in run_reasons.items()
            if run_id in selected and selected[run_id]["status"] == "queued"
        ]
        cancelled = set()
        if candidates:
            cur.execute(
                f"""
                WITH selected AS (
                    SELECT * FROM jsonb_to_recordset(%s::jsonb)
                    AS input(id bigint, reason text, message text, event_uuid text)
                ), cancelled AS (
                    UPDATE {runs} run
                    SET status='cancelled', cancel_requested_at=COALESCE(cancel_requested_at, now()),
                        cancel_reason=selected.reason, heartbeat_at=now(), completed_at=now()
                    FROM selected, {tasks} task
                    WHERE run.id=selected.id AND run.status='queued' AND task.id=run.task_id
                      AND task.last_run_id=run.id AND task.status='queued'
                      AND NOT (run.data ? 'bulk_target_round_id')
                      AND NOT (task.data ? 'bulk_target_round_id')
                      AND lower(COALESCE(task.data->>'deleted_by_user', 'false')) <> 'true'
                    RETURNING run.id,run.task_id,run.source_system,run.batch_id,
                              selected.event_uuid, selected.message
                ), task_updates AS (
                    UPDATE {tasks} task
                    SET status='cancelled',current_stage='complete',completed_at=now(),updated_at=now()
                    FROM cancelled WHERE task.id=cancelled.task_id
                ), lease_updates AS (
                    UPDATE {common._table("account_operation_leases")} lease SET cancel_requested_at=now()
                    FROM cancelled WHERE lease.run_id=cancelled.id
                ), events AS (
                    INSERT INTO {common._table("operation_events")}
                        (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
                    SELECT event_uuid,task_id,id,source_system,event_uuid,'WARNING','complete',
                           'run.cancel_requested',message,'{{"previous_status":"queued","status":"cancelled"}}'::jsonb
                    FROM cancelled
                )
                SELECT id,batch_id FROM cancelled
                """,
                (json.dumps(candidates, ensure_ascii=False),),
            )
            changed = cur.fetchall()
            cancelled = {row["id"] for row in changed}
            batch_ids = {row["batch_id"] for row in changed if row["batch_id"]}
            if batch_ids:
                projection._refresh_batches(cur, batch_ids)
    return {
        run_id: None
        if run_id in cancelled
        else ("任务状态已变化，请刷新后重试" if run_id in selected else "执行实例不存在")
        for run_id in ids
    }


def get_action_tasks_many(task_ids: list[int], *, conn) -> dict[int, dict]:
    """批量读取分发所需的最新 Run 和当前 Run。"""
    if not task_ids:
        return {}
    runs = common._table("operation_runs")
    status = common._compatibility_run_status_sql()
    joins = common._compatibility_run_joins_sql()
    with conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT t.*, b.batch_uuid, b.title AS batch_title, b.batch_type,
                   selected.runs,
                   COALESCE(NULLIF(linked.data->>'bulk_target_round_id', ''),
                            NULLIF(t.data->>'bulk_target_round_id', '')) AS _managed_target_round_id
            FROM {common._table("operation_tasks")} t
            LEFT JOIN {common._table("operation_batches")} b ON b.id=t.batch_id
            LEFT JOIN {runs} linked ON linked.id=t.last_run_id
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(to_jsonb(run) ORDER BY run.run_no, run.id) AS runs
                FROM (
                    SELECT rr.id, rr.run_no, rr.source_system, rr.source_id, rr.status,
                           rr.result_summary, rr.data, rr.progress_stage, rr.error_category, rr.error_code,
                           {common._compatibility_run_projection_sql()}
                    FROM {runs} rr {joins}
                    WHERE rr.id IN (
                        (SELECT latest.id FROM {runs} latest WHERE latest.task_id=t.id
                         ORDER BY latest.run_no DESC, latest.id DESC LIMIT 1),
                        (SELECT rr.id FROM {runs} rr {joins} WHERE rr.task_id=t.id
                         AND ({status}) IN ({common._ACTIVE_RUN_STATUS_SQL})
                         ORDER BY rr.run_no DESC, rr.id DESC LIMIT 1)
                    )
                ) run
            ) selected ON TRUE
            WHERE t.id = ANY(%s)
              AND lower(COALESCE(t.data->>'deleted_by_user', 'false')) <> 'true'
            """,
            (task_ids,),
        )
        tasks = {}
        for row in cur.fetchall():
            task = common._row(row)
            task["runs"] = [common._normalize_compatibility_run(run) for run in task["runs"] or []]
            common._apply_current_run_projection(task, common._select_current_run(task["runs"]))
            tasks[int(task["id"])] = task
    return tasks


def get_managed_retry_targets(target_round_ids: list[int], *, conn) -> dict[int, dict]:
    if not target_round_ids:
        return {}
    with conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(Target.id, Target.batch_id, Target.canonical_target_id).where(
                array_member(Target.id, target_round_ids)
            ),
        )
        return {int(row["id"]): row for row in orm_result.fetchall()}
