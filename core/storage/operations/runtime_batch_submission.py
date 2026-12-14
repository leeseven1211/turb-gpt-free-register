"""批次及集合任务提交和统计。"""
from __future__ import annotations
from sqlalchemy import and_, exists, func, literal, select, update
from sqlalchemy.dialects.postgresql import JSONB, insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationBatch as Batch, OperationRun as Run, OperationTask as Task, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import OperationBatchItem as BatchItem

import json
import uuid
from contextlib import nullcontext
from typing import Iterable
from core.operations import run_log as task_run_log
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection as _projection


def create_runtime_batch(
    *, batch_type: str, title: str, requested_count: int, trigger: str = "manual",
    data: dict | None = None, conn=None,
) -> dict:
    """创建真正参与调度的批次；批次只持有 run 引用，不预占账号资源。"""
    _schema.init_operation_schema()
    batch_uuid = uuid.uuid4().hex
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        entity_row = entities.first(conn, insert(Batch).values(batch_uuid=batch_uuid, source_system='native_operations',
            source_id=batch_uuid, batch_type=str(batch_type), title=_common._text(title, 240), status='queued',
            requested_count=max(0, int(requested_count or 0)), created_by=str(trigger or "manual"),
            data=entities.payload(data or {})).returning(*entities.columns(Batch)))
        return _common._row(dict(entity_row)) or {}


def create_runtime_tasks_many(specifications: list[dict], *, conn) -> list[dict]:
    """在已持账号锁的批量事务中集合创建 Task、Run 和排队事件。"""
    if not specifications:
        return []
    rows = []
    for spec in specifications:
        data = dict(spec.get("data") or {})
        if not data.get("bulk_target_round_id"):
            raise ValueError("集合提交仅接受带固定批量目标的任务")
        task_uuid, run_uuid = uuid.uuid4().hex, uuid.uuid4().hex
        rows.append({
            "task_uuid": task_uuid, "run_uuid": run_uuid,
            "source_system": str(spec.get("source_system") or "native_operations"),
            "source_id": str(spec["source_id"]), "task_type": str(spec["task_type"]),
            "account_id": int(spec["account_id"]), "email": str(spec.get("email") or ""),
            "resource_family": str(spec.get("resource_family") or "openai_interactive"),
            "trigger": str(spec.get("trigger") or "manual_bulk"), "data": _common._scrub(data),
            "cancellation_token": uuid.uuid4().hex,
            "log_file": str(task_run_log.build_path(task_uuid=task_uuid, run_no=1, run_uuid=run_uuid)),
            "event_uuid": uuid.uuid4().hex,
        })
    with conn.cursor() as cur:
        source = entities.recordset(rows, text='source_system source_id')
        entity_rows = entities.rows(conn, select(*entities.columns(Task), Run.id.label('owned_run_id')).join(
            source, and_(source.c.source_system == Task.source_system, source.c.source_id == Task.source_id)).outerjoin(
            Run, Run.id == Task.last_run_id))
        existing = {(row["source_system"], row["source_id"]): dict(row) for row in entity_rows}
        fresh = [row for row in rows if (row["source_system"], row["source_id"]) not in existing]
        created = {}
        if fresh:
            payload = json.dumps(fresh, ensure_ascii=False)
            source = entities.recordset(json.loads(payload), text='task_uuid source_system source_id task_type email trigger',
                bigint='account_id', json_fields='data')
            entity_rows = entities.rows(conn, insert(Task).from_select([
                'task_uuid', 'source_system', 'source_id', 'task_type', 'target_type', 'target_id', 'account_id',
                'email_snapshot', 'requested_action', 'status', 'target_status', 'current_stage', 'next_actions', 'trigger', 'data',
            ], select(source.c.task_uuid, source.c.source_system, source.c.source_id, source.c.task_type, literal('account'),
                source.c.account_id, source.c.account_id, source.c.email, source.c.task_type, literal('queued'), literal('pending'),
                literal('queued'), literal([], type_=JSONB), source.c.trigger, source.c.data), include_defaults=False,
            ).returning(Task.id, Task.task_uuid, Task.source_system, Task.source_id))
            tasks = {row["task_uuid"]: dict(row) for row in entity_rows}
            for row in fresh:
                row["task_id"] = int(tasks[row["task_uuid"]]["id"])
            payload = json.dumps(fresh, ensure_ascii=False)
            source = entities.recordset(json.loads(payload), text='run_uuid source_system resource_family cancellation_token log_file',
                bigint='task_id account_id', json_fields='data')
            entity_rows = entities.rows(conn, insert(Run).from_select([
                'run_uuid', 'task_id', 'run_no', 'source_system', 'source_id', 'status', 'account_id', 'resource_family',
                'cancellation_token', 'log_file', 'data',
            ], select(source.c.run_uuid, source.c.task_id, literal(1), source.c.source_system, source.c.run_uuid, literal('queued'),
                source.c.account_id, source.c.resource_family, source.c.cancellation_token, source.c.log_file, source.c.data),
                include_defaults=False).returning(Run.id, Run.task_id))
            runs = {int(row["task_id"]): int(row["id"]) for row in entity_rows}
            for row in fresh:
                row["run_id"] = runs[row["task_id"]]
                created[(row["source_system"], row["source_id"])] = row
            payload = json.dumps(fresh, ensure_ascii=False)
            source = entities.recordset(json.loads(payload), bigint='task_id run_id')
            entities.change(conn, update(Task).where(Task.id == source.c.task_id).values(root_task_id=Task.id, last_run_id=source.c.run_id))
            source = entities.recordset(json.loads(payload), text='event_uuid source_system', bigint='task_id run_id')
            entities.change(conn, insert(Event).from_select([
                'event_uuid', 'task_id', 'run_id', 'source_system', 'source_id', 'level', 'stage', 'event_type', 'message', 'detail',
            ], select(source.c.event_uuid, source.c.task_id, source.c.run_id, source.c.source_system, source.c.event_uuid,
                literal('INFO'), literal('queued'), literal('run.queued'), literal('任务已加入队列'), literal({}, type_=JSONB)),
                include_defaults=False))
        output = []
        for row in rows:
            identity = (row["source_system"], row["source_id"])
            prior = existing.get(identity)
            if prior:
                if int(prior.get("account_id") or 0) != row["account_id"] or prior.get("task_type") != row["task_type"]:
                    raise ValueError("幂等任务身份与批量目标不一致")
                output.append({"accepted": True, "task_id": int(prior["id"]), "run_id": int(prior["owned_run_id"]), "reused": True})
            else:
                item = created[identity]
                output.append({"accepted": True, "task_id": item["task_id"], "run_id": item["run_id"], "reused": False})
        return output


def refresh_runtime_batches(batch_ids: Iterable[int] | None = None) -> None:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        _projection._refresh_batches(cur, batch_ids)


def mark_runtime_batch_empty(batch_id: int, *, status: str = "failed") -> None:
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        occupied = exists(select(BatchItem.id).where(BatchItem.batch_id == int(batch_id)))
        entities.change(conn, update(Batch).where(Batch.id == int(batch_id), ~occupied).values(
            status=str(status), completed_at=func.now(), skipped_count=func.greatest(Batch.skipped_count, Batch.requested_count)))


def set_runtime_batch_skipped(batch_id: int, skipped: list[dict]) -> None:
    """记录提交阶段未创建 run 的条目，避免批次计数看起来凭空少了账号。"""
    _schema.init_operation_schema()
    safe_items = list(skipped or [])[:5000]
    with _common._connect() as conn, conn.cursor() as cur:
        _projection._lock_projection_batch(cur, int(batch_id))
        entities.change(conn, update(Batch).where(Batch.id == int(batch_id)).values(skipped_count=len(safe_items),
            data=Batch.data.op('||')(entities.payload({"skipped": safe_items}))))
        _projection._refresh_batches(cur, [int(batch_id)])
