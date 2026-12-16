"""注册补密码关联的集合收口；不改写注册认证事实或远端结果。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, func, case, and_, or_
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_entities import (
    OperationTask as Task,
    OperationRun as Run,
    OperationBatch as Batch,
)
from core.storage.orm.record_entities import record_model


import json

from core.storage import records
from core.storage.operations import common
from core.storage.operations.diagnostic_bulk import write_terminal_run_diagnostics_cur

_CHUNK_SIZE = 500


from core.storage.operations.bulk_retry_registration_result import _result as _result


def _chunks(values):
    values = list(values)
    for offset in range(0, len(values), _CHUNK_SIZE):
        yield values[offset : offset + _CHUNK_SIZE]


def _enqueue_projections(cur, parents: list[dict]) -> set[int]:
    """先取得全部 queue 锁，再取得 batch 锁，与既有投影 writer 同序。"""
    by_batch = {
        int(parent["resolved_batch_id"]): str(parent["id"])
        for parent in sorted(parents, key=lambda row: int(row["id"]))
        if parent.get("resolved_batch_id")
    }
    rows = [{"batch_id": batch_id, "source_id": by_batch[batch_id]} for batch_id in sorted(by_batch)]
    for chunk in _chunks(rows):
        cur.execute(
            f"""INSERT INTO {common._table("operation_projection_queue")} AS queue
            (batch_id,reason,source_system,source_id,status,requested_at,available_at)
            SELECT s.batch_id,'registration_completion','registration_completion',s.source_id,
                'queued',now(),now()
            FROM jsonb_to_recordset(%s::jsonb) s(batch_id BIGINT,source_id TEXT) ORDER BY s.batch_id
            ON CONFLICT(batch_id) DO UPDATE SET reason=EXCLUDED.reason,
                source_system=EXCLUDED.source_system,source_id=EXCLUDED.source_id,
                requested_at=CASE WHEN queue.status='succeeded' THEN EXCLUDED.requested_at
                                  ELSE LEAST(queue.requested_at,EXCLUDED.requested_at) END,
                dirty_requested_at=CASE WHEN queue.status='running'
                                       THEN LEAST(queue.dirty_requested_at,EXCLUDED.requested_at) END,
                status=CASE WHEN queue.status='running' THEN 'running' ELSE 'queued' END,
                dirty=CASE WHEN queue.status='running' THEN TRUE ELSE FALSE END,
                available_at=CASE WHEN queue.status='running' THEN queue.available_at
                                  WHEN queue.status='queued' THEN LEAST(queue.available_at,EXCLUDED.available_at)
                                  ELSE EXCLUDED.available_at END,
                completed_at=CASE WHEN queue.status='running' THEN queue.completed_at ELSE NULL END,
                last_error=CASE WHEN queue.status='running' THEN queue.last_error ELSE NULL END,
                updated_at=now() WHERE queue.status<>'failed'""",
            (json.dumps(chunk),),
        )
    for chunk in _chunks(sorted(by_batch)):
        # 即时批次刷新也使用同一 advisory 锁；必须先于 batch 行锁取得。
        cur.execute(
            "SELECT pg_advisory_xact_lock(id) FROM unnest(%s::bigint[]) AS value(id) ORDER BY id", (chunk,)
        )
        cur.fetchall()
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Batch.id)
            .where(_mapped.any_values(_mapped.Batch.id, chunk))
            .order_by(_mapped.Batch.id)
            .with_for_update(key_share=True),
        )
        _mapped_result.fetchall()
        orm.execute(
            cur,
            update(Batch)
            .values(
                projection_status=case((Batch.projection_status == "running", "running"), else_="queued"),
                projection_requested_at=_mapped.Queue.requested_at,
                projection_next_retry_at=None,
                projection_error=case(
                    (Batch.projection_status == "running", Batch.projection_error), else_=None
                ),
            )
            .where(Batch.id.in_(chunk), Batch.id == _mapped.Queue.batch_id, _mapped.Queue.status != "failed"),
        )
    return set(by_batch)


def reconcile_registration_many(cur, *, child_task_ids=(), parent_run_ids=()) -> set[int]:
    """同事务集合刷新准确代次的注册父任务，返回已登记投影的批次 ID。

    调用方拥有账号和正在重试的子 Task 锁。本函数按 queue→batch→父 Run→父
    Task 顺序取得附加锁，并在取得父 Task 锁后重检 last_run_id。
    """
    child_ids = sorted({str(int(value)) for value in child_task_ids if int(value) > 0})
    explicit_ids = sorted({int(value) for value in parent_run_ids if int(value) > 0})
    if not child_ids and not explicit_ids:
        return set()
    parents = {}
    size = max(len(child_ids), len(explicit_ids))
    for offset in range(0, size, _CHUNK_SIZE):
        orm_result = orm.execute(
            cur,
            select(
                *orm.columns(Run),
                Task.last_run_id,
                Task.task_type,
                Task.account_id.label("resolved_account_id"),
                Task.batch_id.label("resolved_batch_id"),
            )
            .join(Task, Task.id == Run.task_id)
            .where(
                Task.task_type == "registration_resume",
                Task.last_run_id == Run.id,
                or_(
                    Run.id.in_(explicit_ids[offset : offset + _CHUNK_SIZE]),
                    and_(
                        Run.data.has_key("completion_handoff"),
                        Run.data["completion_handoff"]["task_id"].astext.in_(
                            child_ids[offset : offset + _CHUNK_SIZE]
                        ),
                    ),
                ),
            )
            .order_by(Run.id),
        )
        for raw in orm_result.fetchall():
            row = dict(raw)
            handoff = (common._decode(row.get("data")) or {}).get("completion_handoff")
            if isinstance(handoff, dict) and handoff.get("task_id"):
                parents[int(row["id"])] = row
    if not parents:
        return set()
    jobs = {}
    for chunk in _chunks(sorted({int(parent["source_id"]) for parent in parents.values()})):
        orm_result = orm.execute(
            cur,
            select(record_model(records.JOBS, schema="record").id, record_model(records.JOBS, schema="record").status).where(
                record_model(records.JOBS, schema="record").id.in_(chunk)
            ),
        )
        jobs.update({int(row["id"]): row["status"] for row in orm_result.fetchall()})
    parents = {
        run_id: parent
        for run_id, parent in parents.items()
        if jobs.get(int(parent["source_id"])) in {"success", "partial_success"}
    }
    if not parents:
        return set()
    batch_ids = _enqueue_projections(cur, list(parents.values()))
    for chunk in _chunks(sorted(parents)):
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Run.id)
            .where(_mapped.any_values(_mapped.Run.id, chunk))
            .order_by(_mapped.Run.id)
            .with_for_update(),
        )
        _mapped_result.fetchall()
    locked_tasks = {}
    for chunk in _chunks(sorted({int(parent["task_id"]) for parent in parents.values()})):
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Task.id, _mapped.Task.last_run_id)
            .where(_mapped.any_values(_mapped.Task.id, chunk))
            .order_by(_mapped.Task.id)
            .with_for_update(),
        )
        locked_tasks.update(
            {int(row["id"]): int(row["last_run_id"] or 0) for row in _mapped_result.fetchall()}
        )
    parents = {
        run_id: parent
        for run_id, parent in parents.items()
        if locked_tasks.get(int(parent["task_id"])) == run_id
    }
    if not parents:
        return batch_ids
    children = {}
    handoffs = {
        run_id: common._decode(parent["data"])["completion_handoff"] for run_id, parent in parents.items()
    }
    for chunk in _chunks(sorted({int(handoff["task_id"]) for handoff in handoffs.values()})):
        orm_result = orm.execute(
            cur,
            select(
                Task.id,
                Task.task_type,
                Run.id.label("run_id"),
                Run.status,
                Run.error_category,
                Run.error_code,
                Run.error_message,
                Run.result_summary,
                Run.completed_at,
            )
            .join(Run, Run.id == Task.last_run_id)
            .where(Task.id.in_(chunk)),
        )
        children.update({int(row["id"]): dict(row) for row in orm_result.fetchall()})
    accounts = {}
    for chunk in _chunks(
        sorted(
            {
                int(parent.get("resolved_account_id") or parent.get("account_id"))
                for parent in parents.values()
                if parent.get("resolved_account_id") or parent.get("account_id")
            }
        )
    ):
        orm_result = orm.execute(
            cur,
            orm.all_columns(record_model(records.ACCOUNTS, schema="record")).where(
                record_model(records.ACCOUNTS, schema="record").id.in_(chunk)
            ),
        )
        accounts.update(
            {int(row["id"]): records.merge_row(records.ACCOUNTS, row) for row in orm_result.fetchall()}
        )
    results = []
    for run_id, parent in parents.items():
        child = children.get(int(handoffs[run_id]["task_id"]))
        if child:
            results.append(
                _result(
                    parent,
                    child,
                    accounts.get(int(parent.get("resolved_account_id") or parent.get("account_id") or 0)),
                )
            )
    for chunk in _chunks(results):
        payload = json.dumps(
            [{k: v for k, v in row.items() if k != "diagnostic"} for row in chunk], ensure_ascii=False
        )
        shape = """run_id BIGINT,task_id BIGINT,status TEXT,stage TEXT,waiting BOOLEAN,
            child_completed_at TIMESTAMPTZ,error_category TEXT,error_code TEXT,error_message TEXT,
            summary JSONB,actions JSONB,event_uuid TEXT,level TEXT,message TEXT,detail JSONB,emit_event BOOLEAN"""
        cur.execute(
            f"""UPDATE {common._table("operation_runs")} r
            SET status=s.status,progress_stage=s.stage,
                completed_at=CASE WHEN s.waiting THEN NULL ELSE COALESCE(s.child_completed_at,now()) END,
                error_category=s.error_category,error_code=s.error_code,error_message=s.error_message,
                result_summary=s.summary
            FROM jsonb_to_recordset(%s::jsonb) s({shape}) WHERE r.id=s.run_id
            RETURNING r.id,r.source_system,r.diagnostic_revision""",
            (payload,),
        )
        written = [row for row in cur.fetchall() if row["diagnostic_revision"] == 0]
        available = {row["run_id"]: row["diagnostic"] for row in chunk if row["diagnostic"] is not None}
        observations = {row["id"]: available[row["id"]] for row in written if row["id"] in available}
        if observations:
            write_terminal_run_diagnostics_cur(
                cur,
                observations=observations,
                include_legacy=False,
                source_systems=tuple(
                    sorted({row["source_system"] for row in written if row["id"] in observations})
                ),
            )
        cur.execute(
            f"""UPDATE {common._table("operation_tasks")} t
            SET status=s.status,current_stage=s.stage,target_status='account_available',
                completed_at=CASE WHEN s.waiting THEN NULL ELSE COALESCE(s.child_completed_at,now()) END,
                error_category=s.error_category,error_code=s.error_code,error_message=s.error_message,
                next_actions=s.actions,updated_at=now()
            FROM jsonb_to_recordset(%s::jsonb) s({shape})
            WHERE t.id=s.task_id AND t.last_run_id=s.run_id""",
            (payload,),
        )
        cur.execute(
            f"""INSERT INTO {common._table("operation_events")}
            (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
            SELECT s.event_uuid,s.task_id,s.run_id,'registration_completion',s.event_uuid,s.level,
                s.stage,'task.completion_updated',s.message,s.detail
            FROM jsonb_to_recordset(%s::jsonb) s({shape}) WHERE s.emit_event ON CONFLICT DO NOTHING""",
            (payload,),
        )
    return batch_ids
