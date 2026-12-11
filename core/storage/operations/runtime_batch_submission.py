"""批次及集合任务提交和统计。"""
from __future__ import annotations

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
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_batches')} (
                batch_uuid, source_system, source_id, batch_type, title, status,
                requested_count, created_by, data
            ) VALUES (%s, 'native_operations', %s, %s, %s, 'queued', %s, %s, %s::jsonb)
            RETURNING *
            """,
            (
                batch_uuid, batch_uuid, str(batch_type), _common._text(title, 240),
                max(0, int(requested_count or 0)), str(trigger or "manual"), _common._json(data or {}),
            ),
        )
        return _common._row(dict(cur.fetchone())) or {}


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
        cur.execute(f"""SELECT t.*,r.id AS owned_run_id FROM {_common._table('operation_tasks')} t
          JOIN jsonb_to_recordset(%s::jsonb) AS s(source_system TEXT,source_id TEXT)
            ON s.source_system=t.source_system AND s.source_id=t.source_id
          LEFT JOIN {_common._table('operation_runs')} r ON r.id=t.last_run_id""", (json.dumps(rows, ensure_ascii=False),))
        existing = {(row["source_system"], row["source_id"]): dict(row) for row in cur.fetchall()}
        fresh = [row for row in rows if (row["source_system"], row["source_id"]) not in existing]
        created = {}
        if fresh:
            payload = json.dumps(fresh, ensure_ascii=False)
            cur.execute(f"""INSERT INTO {_common._table('operation_tasks')}
              (task_uuid,source_system,source_id,task_type,target_type,target_id,account_id,email_snapshot,
               requested_action,status,target_status,current_stage,next_actions,trigger,data)
              SELECT s.task_uuid,s.source_system,s.source_id,s.task_type,'account',s.account_id,s.account_id,s.email,
                     s.task_type,'queued','pending','queued','[]'::jsonb,s.trigger,s.data
              FROM jsonb_to_recordset(%s::jsonb) AS s(task_uuid TEXT,source_system TEXT,source_id TEXT,
                task_type TEXT,account_id BIGINT,email TEXT,trigger TEXT,data JSONB)
              RETURNING id,task_uuid,source_system,source_id""", (payload,))
            tasks = {row["task_uuid"]: dict(row) for row in cur.fetchall()}
            for row in fresh:
                row["task_id"] = int(tasks[row["task_uuid"]]["id"])
            payload = json.dumps(fresh, ensure_ascii=False)
            cur.execute(f"""INSERT INTO {_common._table('operation_runs')}
              (run_uuid,task_id,run_no,source_system,source_id,status,account_id,resource_family,cancellation_token,log_file,data)
              SELECT s.run_uuid,s.task_id,1,s.source_system,s.run_uuid,'queued',s.account_id,s.resource_family,s.cancellation_token,s.log_file,s.data
              FROM jsonb_to_recordset(%s::jsonb) AS s(run_uuid TEXT,task_id BIGINT,source_system TEXT,
                account_id BIGINT,resource_family TEXT,cancellation_token TEXT,log_file TEXT,data JSONB)
              RETURNING id,task_id""", (payload,))
            runs = {int(row["task_id"]): int(row["id"]) for row in cur.fetchall()}
            for row in fresh:
                row["run_id"] = runs[row["task_id"]]
                created[(row["source_system"], row["source_id"])] = row
            payload = json.dumps(fresh, ensure_ascii=False)
            cur.execute(f"""UPDATE {_common._table('operation_tasks')} t SET root_task_id=t.id,last_run_id=s.run_id
              FROM jsonb_to_recordset(%s::jsonb) AS s(task_id BIGINT,run_id BIGINT) WHERE t.id=s.task_id""", (payload,))
            cur.execute(f"""INSERT INTO {_common._table('operation_events')}
              (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
              SELECT s.event_uuid,s.task_id,s.run_id,s.source_system,s.event_uuid,'INFO','queued','run.queued','任务已加入队列','{{}}'::jsonb
              FROM jsonb_to_recordset(%s::jsonb) AS s(event_uuid TEXT,task_id BIGINT,run_id BIGINT,source_system TEXT)""", (payload,))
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
        cur.execute(
            f"""
            UPDATE {_common._table('operation_batches')}
            SET status=%s, completed_at=now(),
                skipped_count=GREATEST(skipped_count, requested_count)
            WHERE id=%s AND NOT EXISTS (
                SELECT 1 FROM {_common._table('operation_batch_items')} item WHERE item.batch_id=%s
            )
            """,
            (str(status), int(batch_id), int(batch_id)),
        )


def set_runtime_batch_skipped(batch_id: int, skipped: list[dict]) -> None:
    """记录提交阶段未创建 run 的条目，避免批次计数看起来凭空少了账号。"""
    _schema.init_operation_schema()
    safe_items = list(skipped or [])[:5000]
    with _common._connect() as conn, conn.cursor() as cur:
        _projection._lock_projection_batch(cur, int(batch_id))
        cur.execute(
            f"""
            UPDATE {_common._table('operation_batches')}
            SET skipped_count=%s,
                data=data || %s::jsonb
            WHERE id=%s
            """,
            (len(safe_items), _common._json({"skipped": safe_items}), int(batch_id)),
        )
        _projection._refresh_batches(cur, [int(batch_id)])
