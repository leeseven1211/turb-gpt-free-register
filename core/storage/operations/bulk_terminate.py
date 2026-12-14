"""批量终止的不可变 Run 范围；实际安全结算不借用此仓储事务。"""

from __future__ import annotations

from sqlalchemy import select, update, func, case, and_, or_, cast, BigInteger, Text, literal
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationMutationReceipt as Receipt,
    OperationTerminateTarget as TerminateTarget,
)
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run
from core.storage.orm.record_entities import record_model


import json

from core.operations.control_policy import supports_task_center_termination
from core.storage.operations import bulk_facts, bulk_mutations as commands, common

from core.storage import records

Account = record_model(records.ACCOUNTS, schema="record")

TABLE = "operation_bulk_terminate_targets"


def init():
    commands.init()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""CREATE TABLE IF NOT EXISTS {common._table(TABLE)} (
            command_id BIGINT NOT NULL REFERENCES {common._table(commands._COMMANDS)}(id) ON DELETE CASCADE,
            ordinal INTEGER NOT NULL,
            task_id BIGINT NOT NULL,
            run_id BIGINT,
            task_type TEXT NOT NULL,
            source_system TEXT NOT NULL,
            initial_status TEXT NOT NULL,
            reason_code TEXT,
            PRIMARY KEY(command_id,ordinal)
        )""")


def freeze(command_id, task_ids, *, conn):
    tasks = bulk_facts.get_action_tasks_many(task_ids, conn=conn)
    with conn.cursor() as cur:
        rows = []
        for ordinal, task_id in enumerate(task_ids):
            task = tasks.get(task_id) or {}
            active = next(
                (
                    run
                    for run in reversed(task.get("runs") or [])
                    if run["status"] in common._ACTIVE_RUN_STATUSES
                ),
                None,
            )
            state = str(task.get("status") or "")
            reason = (
                "task_not_found"
                if not task
                else (
                    "target_not_running"
                    if not supports_task_center_termination(task)
                    or state not in common._ACTIVE_RUN_STATUSES
                    or state == "queued"
                    or not active
                    else None
                )
            )
            rows.append(
                {
                    "ordinal": ordinal,
                    "task_id": task_id,
                    "run_id": active["id"] if active else None,
                    "task_type": task.get("task_type") or "",
                    "source_system": task.get("source_system") or "",
                    "initial_status": state,
                    "reason_code": reason,
                }
            )
        cur.execute(
            f"""INSERT INTO {common._table(TABLE)}
            (command_id,ordinal,task_id,run_id,task_type,source_system,initial_status,reason_code)
            SELECT %s,s.ordinal,s.task_id,s.run_id,s.task_type,s.source_system,s.initial_status,s.reason_code
            FROM jsonb_to_recordset(%s::jsonb) AS s(ordinal INTEGER,task_id BIGINT,run_id BIGINT,
                task_type TEXT,source_system TEXT,initial_status TEXT,reason_code TEXT)""",
            (command_id, json.dumps(rows, ensure_ascii=False)),
        )


def targets(command_id):
    with common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            orm.all_columns(TerminateTarget)
            .where(TerminateTarget.command_id == command_id)
            .order_by(TerminateTarget.ordinal),
        )
        return [dict(row) for row in orm_result.fetchall()]


def read_target(task_id, run_id):
    with common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(
                *orm.columns(Run),
                Task.last_run_id,
                Task.task_type,
                Task.source_system.label("task_source"),
                Task.parent_task_id,
                Task.email_snapshot,
            )
            .join(Task, Task.id == Run.task_id)
            .where(Run.id == run_id, Task.id == task_id),
        )
        row = orm_result.fetchone()
        return dict(row) if row else None


def receipt_items(command_id):
    with common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(Receipt.chunk_index, Receipt.items)
            .where(Receipt.command_id == command_id)
            .order_by(Receipt.chunk_index),
        )
        return {int(row["chunk_index"]): row["items"][0] for row in orm_result.fetchall()}


def assert_owner(command_id, *, run_id, execution_id):
    with common._connect() as conn, conn.cursor() as cur:
        command = commands.get_command(command_id, conn=conn)
        commands._execution_fence(cur, command, run_id, execution_id)


def project_codex(run):
    """补齐原 Codex 终止的账号投影；旧 Run 永不清空后续执行的引用。"""
    state = str(run["status"])
    terminal = state not in common._ACTIVE_RUN_STATUSES
    with common._connect() as conn, conn.cursor() as cur:
        orm.execute(
            cur,
            update(Account)
            .values(
                codex_execution_status="empty" if terminal else state,
                codex_last_run_status=case((literal(terminal), state), else_=Account.codex_last_run_status),
                codex_active_run_id=case((literal(terminal), None), else_=int(run["id"])),
                codex_status=case(
                    (func.lower(func.coalesce(Account.codex_credential_state, "")) == "valid", "success"),
                    (
                        func.lower(func.coalesce(Account.codex_credential_state, ""))
                        == "pending_confirmation",
                        "pending_confirmation",
                    ),
                    (
                        or_(
                            func.lower(func.coalesce(Account.codex_credential_state, "")) == "deactivated",
                            literal(state) == "deactivated",
                        ),
                        "deactivated",
                    ),
                    (
                        and_(
                            func.lower(func.coalesce(Account.codex_status, "")) != "success",
                            literal(state).in_(["failed", "cancelled", "interrupted", "attention_required"]),
                        ),
                        "stopped" if state == "cancelled" else state,
                    ),
                    (
                        and_(
                            func.lower(func.coalesce(Account.codex_status, "")) != "success",
                            literal("empty" if terminal else state).in_(["queued", "running", "cancelling"]),
                        ),
                        "retrying",
                    ),
                    else_=Account.codex_status,
                ),
                data=Account.data.op("||")({"codex_error": "用户手动终止 Codex 补跑"}),
                updated_at=cast(func.current_timestamp(), Text),
            )
            .where(
                or_(
                    Account.id == run.get("account_id"),
                    and_(
                        literal(run.get("account_id"), BigInteger).is_(None),
                        func.lower(Account.email) == func.lower(run.get("email_snapshot") or ""),
                    ),
                ),
                or_(Account.codex_active_run_id.is_(None), Account.codex_active_run_id == int(run["id"])),
                ~select(Run.id)
                .where(
                    Run.account_id == Account.id,
                    Run.id != int(run["id"]),
                    Run.resource_family == "openai_interactive",
                    Run.status.in_(common._ACTIVE_RUN_STATUSES),
                )
                .exists(),
            ),
        )
