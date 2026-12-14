"""重试子任务后集合收口父任务；保留每次父执行的审计边界。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, delete, func
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease

from collections import defaultdict
import json
import uuid

from core.operations import run_log
from core.operations.diagnostics.adapters.aggregates import parent_status_observation
from core.storage.operations import common, diagnostic_bulk

_CHUNK = 500


from core.storage.operations.bulk_retry_parent_results import (
    _mapping as _mapping,
    _ordinary_state as _ordinary_state,
    _child_summary as _child_summary,
)


def reconcile_parents_many(cur, parent_task_ids: list[int], *, child_task_ids=()) -> dict:
    """调用者同事务已更新子 Task/Run；返回批次及应交注册收口的父 Run。

    注册链先只读分流，由注册 helper 取得 queue→batch→Run→Task 锁。
    普通父任务按旧单项路径的 Run→Task 顺序集合锁定，并复核 last_run_id；
    不在这里提交、刷新批次或执行远端动作。SQL 每块最多接受 500 个父目标。
    """
    ids = sorted({int(value) for value in parent_task_ids if value})
    children = {int(value) for value in child_task_ids if value}
    batches, registrations = set(), set()
    for offset in range(0, len(ids), _CHUNK):
        result = _reconcile_chunk(cur, ids[offset : offset + _CHUNK], children)
        batches.update(result["batch_ids"])
        registrations.update(result["registration_run_ids"])
    return {"batch_ids": batches, "registration_run_ids": registrations}


def _reconcile_chunk(cur, ids: list[int], retried_children: set[int]) -> dict:
    orm_result = orm.execute(
        cur,
        select(*orm.columns(Task), Run.data.label("observed_run_data"))
        .outerjoin(Run, Run.id == Task.last_run_id)
        .where(array_member(Task.id, ids))
        .order_by(Task.id),
    )
    observed = {int(row["id"]): dict(row) for row in orm_result.fetchall()}
    registration_parents = {
        task_id for task_id, task in observed.items() if task["source_system"] == "registration_chains"
    }
    automatic = set()
    if registration_parents and retried_children:
        orm_result = orm.execute(
            cur,
            select(Task.id, Task.parent_task_id).where(
                array_member(Task.parent_task_id, sorted(registration_parents)),
                Task.data["registration_completion"].astext == "true",
            ),
        )
        automatic = {
            int(row["parent_task_id"]) for row in orm_result.fetchall() if int(row["id"]) in retried_children
        }
    registration_runs = set()
    for task_id in registration_parents:
        parent = observed[task_id]
        if task_id in automatic or _mapping(parent.get("observed_run_data")).get("completion_handoff"):
            if parent.get("last_run_id"):
                registration_runs.add(int(parent["last_run_id"]))
            del observed[task_id]
    if not observed:
        return {"batch_ids": set(), "registration_run_ids": registration_runs}
    run_ids = sorted({int(task["last_run_id"]) for task in observed.values() if task.get("last_run_id")})
    _mapped_result = _mapped.operation(
        cur,
        _mapped.select(*_mapped.columns(_mapped.Run))
        .where(_mapped.any_values(_mapped.Run.id, run_ids))
        .order_by(_mapped.Run.id)
        .with_for_update(),
    )
    runs = {int(row["id"]): dict(row) for row in _mapped_result.fetchall()}
    _mapped_result = _mapped.operation(
        cur,
        _mapped.select(*_mapped.columns(_mapped.Task))
        .where(_mapped.any_values(_mapped.Task.id, sorted(observed)))
        .order_by(_mapped.Task.id)
        .with_for_update(),
    )
    parents = {
        int(row["id"]): dict(row)
        for row in _mapped_result.fetchall()
        if int(row.get("last_run_id") or 0) == int(observed[int(row["id"])].get("last_run_id") or 0)
    }
    if not parents:
        return {"batch_ids": set(), "registration_run_ids": registration_runs}
    orm_result = orm.execute(
        cur,
        select(
            Task.id,
            Task.parent_task_id,
            Task.status,
            Task.task_type,
            Task.last_run_id,
            Run.result_summary,
            Run.error_message,
            Run.error_code,
            Run.data,
        )
        .outerjoin(Run, Run.id == Task.last_run_id)
        .where(array_member(Task.parent_task_id, sorted(parents)))
        .order_by(Task.id),
    )
    grouped = defaultdict(list)
    for row in orm_result.fetchall():
        grouped[int(row["parent_task_id"])].append(dict(row))
    changes, reopen = [], []
    terminal_observations = {}
    terminal_sources = set()
    batches = set()
    for task_id, parent in parents.items():
        children = grouped[task_id]
        if not children:
            continue
        state = _ordinary_state(children)
        run = runs.get(int(parent.get("last_run_id") or 0))
        waiting = state["status"] == "waiting"
        replacement = bool(run and waiting and (run["status"] in common._TERMINAL_STATUSES))
        write_run = bool(run and (replacement or run["status"] not in common._TERMINAL_STATUSES))
        summary = _mapping(run.get("result_summary")) if run and not replacement else {}
        summary.update(_child_summary(children))
        change = {
            "task_id": task_id,
            "run_id": int(run["id"]) if run else None,
            **state,
            "summary": common._scrub(summary),
            "source_system": str(parent.get("source_system") or "native_operations"),
            "write_run": write_run,
            "emit": write_run and (state.get("emit", True)),
            "event_uuid": uuid.uuid4().hex,
        }
        changes.append(change)
        if write_run and not waiting:
            terminal_observations[run["id"]] = parent_status_observation(children)
            terminal_sources.add(run["source_system"])
        if parent.get("batch_id"):
            batches.add(int(parent["batch_id"]))
        if replacement:
            run_uuid = uuid.uuid4().hex
            data = _mapping(run.get("data")) or _mapping(parent.get("data"))
            reopen.append(
                {
                    "task_id": task_id,
                    "task_uuid": parent["task_uuid"],
                    "run_uuid": run_uuid,
                    "source_system": change["source_system"],
                    "account_id": parent.get("account_id"),
                    "batch_id": run.get("batch_id") or parent.get("batch_id"),
                    "resource_family": run.get("resource_family") or "completion_coordinator",
                    "data": common._scrub(data),
                    "cancellation_token": uuid.uuid4().hex,
                    "event_uuid": uuid.uuid4().hex,
                }
            )
    if not changes:
        return {"batch_ids": batches, "registration_run_ids": registration_runs}
    if reopen:
        _append_waiting_runs(cur, reopen, changes)
    _write_changes(cur, changes)
    if terminal_observations:
        diagnostic_bulk.write_terminal_run_diagnostics_cur(
            cur,
            observations=terminal_observations,
            source_systems=tuple(terminal_sources),
            include_legacy=False,
        )
    return {"batch_ids": batches, "registration_run_ids": registration_runs}


def _append_waiting_runs(cur, reopen: list[dict], changes: list[dict]) -> None:
    orm_result = orm.execute(
        cur,
        select(Run.task_id, (func.coalesce(func.max(Run.run_no), 0) + 1).label("run_no"))
        .where(array_member(Run.task_id, [row["task_id"] for row in reopen]))
        .group_by(Run.task_id),
    )
    numbers = {int(row["task_id"]): int(row["run_no"]) for row in orm_result.fetchall()}
    for row in reopen:
        row["run_no"] = numbers.get(row["task_id"], 1)
        row["log_file"] = str(
            run_log.build_path(task_uuid=row["task_uuid"], run_no=row["run_no"], run_uuid=row["run_uuid"])
        )
    cur.execute(
        f"""INSERT INTO {common._table("operation_runs")}
        (run_uuid,task_id,run_no,source_system,source_id,status,batch_id,account_id,
         resource_family,cancellation_token,log_file,data)
        SELECT s.run_uuid,s.task_id,s.run_no,s.source_system,s.run_uuid,'waiting',s.batch_id,s.account_id,
            s.resource_family,s.cancellation_token,s.log_file,s.data
        FROM jsonb_to_recordset(%s::jsonb) s(run_uuid TEXT,task_id BIGINT,run_no INTEGER,source_system TEXT,
            batch_id BIGINT,account_id BIGINT,resource_family TEXT,cancellation_token TEXT,log_file TEXT,data JSONB)
        RETURNING id,task_id""",
        (json.dumps(reopen, ensure_ascii=False),),
    )
    new_ids = {int(row["task_id"]): int(row["id"]) for row in cur.fetchall()}
    for change in changes:
        if change["task_id"] in new_ids:
            change["run_id"] = new_ids[change["task_id"]]
    for row in reopen:
        row["run_id"] = new_ids[row["task_id"]]
    cur.execute(
        f"""INSERT INTO {common._table("operation_events")}
        (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
        SELECT s.event_uuid,s.task_id,s.run_id,s.source_system,s.event_uuid,'INFO','waiting',
            'run.waiting','任务等待子任务完成','{{}}'::jsonb
        FROM jsonb_to_recordset(%s::jsonb) s(event_uuid TEXT,task_id BIGINT,run_id BIGINT,source_system TEXT)""",
        (json.dumps(reopen, ensure_ascii=False),),
    )
    for row in reopen:
        if not row["data"].get("bulk_target_round_id"):
            run_log.append(
                row["log_file"],
                level="INFO",
                message="任务等待子任务完成",
                task_id=row["task_id"],
                run_id=row["run_id"],
                stage="waiting",
                event_type="run.waiting",
            )


def _write_changes(cur, changes: list[dict]) -> None:
    payload = json.dumps(changes, ensure_ascii=False)
    cur.execute(
        f"""UPDATE {common._table("operation_tasks")} t
        SET status=s.status,target_status=s.target_status,current_stage=s.stage,next_actions=s.actions,
            completed_at=CASE WHEN s.status='waiting' THEN NULL ELSE now() END,updated_at=now(),
            last_run_id=COALESCE(s.run_id,t.last_run_id)
        FROM jsonb_to_recordset(%s::jsonb) s(task_id BIGINT,run_id BIGINT,status TEXT,
            target_status TEXT,stage TEXT,actions JSONB) WHERE t.id=s.task_id""",
        (payload,),
    )
    cur.execute(
        f"""UPDATE {common._table("operation_runs")} r
        SET status=s.status,progress_stage=s.stage,heartbeat_at=now(),result_summary=s.summary,
            completed_at=CASE WHEN s.status='waiting' THEN NULL ELSE now() END,
            duration_ms=CASE WHEN s.status<>'waiting' THEN
                GREATEST(0,(EXTRACT(EPOCH FROM (now()-COALESCE(r.started_at,r.created_at)))*1000)::BIGINT)
                ELSE r.duration_ms END
        FROM jsonb_to_recordset(%s::jsonb) s(run_id BIGINT,status TEXT,stage TEXT,
            summary JSONB,write_run BOOLEAN)
        WHERE r.id=s.run_id AND s.write_run""",
        (payload,),
    )
    waiting = [row["run_id"] for row in changes if row["write_run"] and row["status"] == "waiting"]
    if waiting:
        orm.execute(cur, delete(Lease).where(array_member(Lease.run_id, waiting)))
    cur.execute(
        f"""INSERT INTO {common._table("operation_events")}
        (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
        SELECT s.event_uuid,s.task_id,s.run_id,
            s.source_system,
            s.event_uuid,s.level,s.stage,s.event_type,s.message,
            '{{}}'::jsonb
        FROM jsonb_to_recordset(%s::jsonb) s(event_uuid TEXT,task_id BIGINT,run_id BIGINT,
            source_system TEXT,level TEXT,stage TEXT,event_type TEXT,message TEXT,
            summary JSONB,emit BOOLEAN) WHERE s.emit""",
        (payload,),
    )
