"""创建任务和原生执行代际。"""
from __future__ import annotations

import uuid
from collections.abc import Callable
from contextlib import nullcontext
from typing import Any
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.bulk_operations import execution as bulk_execution
from core.operations.runtime import OperationAccountDeactivated
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema


def _insert_runtime_run(
    cur,
    *,
    task_id: int,
    run_no: int,
    source_system: str,
    account_id: int | None,
    batch_id: int | None,
    resource_family: str,
    data: dict | None,
    initial_status: str = "queued",
    task_uuid: str | None = None,
) -> dict:
    status_value = "waiting" if str(initial_status or "").strip().lower() == "waiting" else "queued"
    run_uuid = uuid.uuid4().hex
    cancellation_token = uuid.uuid4().hex
    if not task_uuid:
        cur.execute(f"SELECT task_uuid FROM {_common._table('operation_tasks')} WHERE id=%s", (int(task_id),))
        task_row = cur.fetchone()
        if not task_row:
            raise LookupError("任务不存在")
        task_uuid = str(task_row["task_uuid"])
    log_file = task_run_log.build_path(
        task_uuid=str(task_uuid), run_no=int(run_no), run_uuid=run_uuid,
    )
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_runs')} (
            run_uuid, task_id, run_no, source_system, source_id, status,
            batch_id, account_id, resource_family, cancellation_token, log_file, data
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s::jsonb)
        RETURNING *
        """,
        (
            run_uuid, int(task_id), int(run_no), str(source_system), run_uuid, status_value,
            batch_id, account_id,
            str(resource_family or "openai_interactive"), cancellation_token, log_file, _common._json(data or {}),
        ),
    )
    run = dict(cur.fetchone())
    event_uuid = uuid.uuid4().hex
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_events')} (
            event_uuid, task_id, run_id, source_system, source_id,
            level, stage, event_type, message, detail
        ) VALUES (%s,%s,%s,%s,%s,'INFO',%s,%s,%s,'{{}}'::jsonb)
        """,
        (
            event_uuid, int(task_id), int(run["id"]), str(source_system), event_uuid,
            status_value,
            "run.waiting" if status_value == "waiting" else "run.queued",
            "任务等待子任务完成" if status_value == "waiting" else "任务已加入队列",
        ),
    )
    if not (data or {}).get("bulk_target_round_id"):
        task_run_log.append(
            log_file, level="INFO", message="任务等待子任务完成" if status_value == "waiting" else "任务已加入队列",
            task_id=int(task_id), run_id=int(run["id"]), stage=status_value,
            event_type="run.waiting" if status_value == "waiting" else "run.queued",
        )
    return run


def create_runtime_task(
    *,
    task_type: str,
    account_id: int | None,
    email: str,
    trigger: str = "manual",
    batch_id: int | None = None,
    batch_ordinal: int | None = None,
    parent_task_id: int | None = None,
    team_id: int | None = None,
    resource_family: str = "openai_interactive",
    data: dict | None = None,
    source_system: str = "native_operations",
    source_id: str | None = None,
    idempotency_key: str | None = None,
    account_request: bool = False,
    lock_account_request: bool = False,
    claim_before_create: Callable[[Any], bool] | None = None,
    conn=None,
) -> dict:
    """原子创建逻辑任务和第一次执行。

    ``source_id``/``idempotency_key`` are optional external submission keys.
    When supplied, a retried HTTP request returns the existing logical task and
    current run instead of creating another remote action.  The account/family
    partial unique index remains the second, database-enforced duplicate guard.
    """
    from core.storage.operations import runtime

    _schema.init_operation_schema()
    task_uuid = uuid.uuid4().hex
    source_system_value = str(source_system or "native_operations").strip()[:120] or "native_operations"
    source_value = str(source_id or idempotency_key or "").strip() or task_uuid
    account_value = int(account_id) if account_id else None
    team_value = int(team_id) if team_id is not None else None
    if team_value is not None and not 0 < team_value <= 2**63 - 1:
        raise ValueError("team_id 必须是 64 位正整数")
    managed_source_run_id = bulk_execution.source_run_for_creation(account_id=account_value, data=data)
    with (_common._connect() if conn is None else nullcontext(conn)) as conn, conn.cursor() as cur:
        if lock_account_request:
            # 共享邮箱的锚点可能改变，同一个目标集合仍共用一把事务锁。
            record_store.advisory_xact_lock(conn, source_value)
        managed = bulk_execution.lock_run(conn, managed_source_run_id) if managed_source_run_id else None
        if managed:
            data = {**(data or {}), "bulk_target_round_id": int(managed["id"])}
        if account_value:
            account = (_common._settlement_account(cur, account_value, for_update=True)
                       if _common.current_settlement_domain() is not None else record_store.get_row(
                record_store.ACCOUNTS,
                account_value,
                conn=conn,
                for_update=True,
            ))
            if not account_request and _common._account_is_deactivated(account):
                raise OperationAccountDeactivated("账号已废号，禁止创建任务")
        if source_id or idempotency_key:
            cur.execute(
                f"""
                SELECT * FROM {_common._table('operation_tasks')}
                WHERE source_system=%s AND source_id=%s
                FOR UPDATE
                """,
                (source_system_value, source_value),
            )
            existing = cur.fetchone()
            if existing:
                if account_request and _common._task_is_user_deleted(dict(existing)):
                    return {"request_rejected": {"error": "原任务已从任务中心删除，请重新发起操作"}}
                order = "ASC" if account_request else "DESC"
                cur.execute(
                    f"""
                    SELECT * FROM {_common._table('operation_runs')}
                    WHERE task_id=%s ORDER BY run_no {order}, id {order} LIMIT 1
                    """,
                    (int(existing["id"]),),
                )
                current_run = cur.fetchone()
                result = _common._row(dict(existing)) or {}
                result["run"] = _common._row(dict(current_run)) if current_run else None
                result["idempotent"] = True
                return result
        if account_request and account_value and _common._account_is_deactivated(account):
            raise OperationAccountDeactivated("账号已废号，禁止创建任务")
        if claim_before_create is not None:
            from core.storage.operations.account_stage_work import account_stage_scope
            with account_stage_scope(conn) as work:
                claimed = claim_before_create(work)
            if not claimed:
                return {"request_rejected": {"busy": True, "error": "该账号已有排队或运行中的账号操作"}}
        cur.execute(
            f"""
            INSERT INTO {_common._table('operation_tasks')} (
                task_uuid, source_system, source_id, batch_id, parent_task_id, team_id,
                task_type, target_type, target_id, account_id, email_snapshot,
                requested_action, status, target_status, current_stage,
                next_actions, trigger, data
            ) VALUES (
                %s, %s, %s, %s, %s, %s,
                %s, 'account', %s, %s, %s,
                %s, 'queued', 'pending', 'queued',
                '[]'::jsonb, %s, %s::jsonb
            ) RETURNING *
            """,
            (
                task_uuid, source_system_value, source_value, batch_id, parent_task_id, team_value, str(task_type),
                account_value, account_value, str(email or "").strip(), str(task_type),
                str(trigger or "manual"), _common._json(data or {}),
            ),
        )
        task = dict(cur.fetchone())
        if not task.get("parent_task_id"):
            cur.execute(
                f"UPDATE {_common._table('operation_tasks')} SET root_task_id=id WHERE id=%s",
                (int(task["id"]),),
            )
        else:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_tasks')} child
                SET root_task_id=COALESCE(parent.root_task_id, parent.id)
                FROM {_common._table('operation_tasks')} parent
                WHERE child.id=%s AND parent.id=child.parent_task_id
                """,
                (int(task["id"]),),
            )
        run = runtime._insert_runtime_run(
            cur,
            task_id=int(task["id"]),
            run_no=1,
            task_uuid=task_uuid,
            source_system=source_system_value,
            account_id=account_value,
            batch_id=int(batch_id) if batch_id else None,
            resource_family=resource_family,
            data=data,
        )
        if managed:
            bulk_execution.inherit(conn, int(run["id"]), source_run_id=managed_source_run_id, step_key=str(task_type), parent_task_id=int(managed.get("task_id") or 0) or int(task["id"]))
            bulk_execution.changed(conn, managed)
        cur.execute(
            f"UPDATE {_common._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
            (int(run["id"]), int(task["id"])),
        )
        if batch_id:
            ordinal = int(batch_ordinal or 0)
            if ordinal <= 0:
                cur.execute(
                    f"SELECT COALESCE(MAX(ordinal), 0) + 1 AS n FROM {_common._table('operation_batch_items')} WHERE batch_id=%s",
                    (int(batch_id),),
                )
                ordinal = int(cur.fetchone()["n"])
            cur.execute(
                f"""
                INSERT INTO {_common._table('operation_batch_items')} (batch_id, task_id, run_id, ordinal)
                VALUES (%s, %s, %s, %s)
                """,
                (int(batch_id), int(task["id"]), int(run["id"]), ordinal),
            )
        task = _common._row(task) or {}
        task["run"] = _common._row(run) or {}
        task["idempotent"] = False
        if parent_task_id:
            runtime._reconcile_parent_task_cur(cur, int(parent_task_id), child_task_id=int(task["id"]))
        return task
