"""Team 批量内联重跑的会话锁与逐项回执。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

import json

from sqlalchemy import select, update, func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationMutationCommand as Command,
    OperationMutationReceipt as Receipt,
)

from collections.abc import Mapping
from contextlib import contextmanager
from typing import Any


def inline_task_retry_items(command_id: int) -> dict[int, dict]:
    """读取任务中心已经提交的逐项回执，进程重入只补余项。"""
    from core.storage.operations import bulk_mutations as commands

    with commands.common._connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(Receipt.items).where(Receipt.command_id == int(command_id)).order_by(Receipt.chunk_index),
        )
        return {int(item["key"]): dict(item) for row in orm_result.fetchall() for item in row["items"]}


@contextmanager
def inline_task_retry_owner(command_id: int):
    """会话锁只串行同一集合处理器，不开启包住子请求的外层事务。"""
    from core.storage import postgres
    from core.storage.operations import bulk_mutations as commands
    from psycopg.rows import dict_row

    key = f"{commands.common._schema_name()}:task-center-team-retry:{int(command_id)}"
    with postgres.connect(row_factory=dict_row, autocommit=True) as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_lock(hashtextextended(%s,0)) AS owned", (key,))
        owned = bool(cur.fetchone()["owned"])
        try:
            yield owned
        finally:
            if owned:
                cur.execute("SELECT pg_advisory_unlock(hashtextextended(%s,0))", (key,))


def _lock_inline_task_retry(cur, command_id: int) -> dict:
    """仅 HTTP 内联接缝可以不使用 Worker execution fence。"""
    from core.storage.operations import bulk_mutations as commands

    _mapped_result = _mapped.operation(
        cur,
        _mapped.select(*_mapped.columns(_mapped.Command))
        .where(_mapped.Command.id == int(command_id))
        .with_for_update(),
    )
    row = _mapped_result.fetchone()
    if row is None or row["operation"] != "task_center_team_retry" or row["task_id"] is not None:
        raise ValueError("inline_task_retry_command_invalid")
    return dict(row)


def save_inline_task_retry_item(command_id: int, ordinal: int, item: Mapping[str, Any]) -> None:
    """子请求独立提交后保存回执；重复提交保留先前已经持久的结果。"""
    from core.storage.operations import bulk_mutations as commands

    with commands.common._connect() as conn, conn.cursor() as cur:
        commands._lock_inline_task_retry(cur, command_id)
        orm.execute(
            cur,
            pg_insert(Receipt)
            .values(
                command_id=int(command_id),
                chunk_index=int(ordinal),
                execution_id="task_center_http",
                items=json.loads(commands._json([dict(item)])),
                outcome=str(item["status"]),
            )
            .on_conflict_do_nothing(index_elements=[Receipt.command_id, Receipt.chunk_index]),
        )


def finish_inline_task_retry(command_id: int, result: Mapping[str, Any]) -> dict:
    """完整固定名单都有回执后保存旧 HTTP 包络，后续先重放该结果。"""
    from core.storage.operations import bulk_mutations as commands

    with commands.common._connect() as conn, conn.cursor() as cur:
        command = commands._lock_inline_task_retry(cur, command_id)
        if command["result"] is not None:
            return dict(command["result"])
        orm_result = orm.execute(
            cur,
            select(func.count().label("n")).select_from(Receipt).where(Receipt.command_id == int(command_id)),
        )
        if int(orm_result.fetchone()["n"]) != len(command["targets"]):
            raise ValueError("inline_task_retry_receipts_incomplete")
        orm_result = orm.execute(
            cur,
            update(Command)
            .values(result=json.loads(commands._json(result)), completed_at=func.now())
            .where(Command.id == int(command_id)),
        )
        return dict(result)
