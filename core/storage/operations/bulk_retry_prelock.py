"""原生批量重跑的父上下文预锁、候选校验和待写入 Run 数据。"""

from __future__ import annotations

from sqlalchemy import select, and_, or_
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run


from core.storage.operations import common


def prelock_selected_parents(
    conn,
    specs: list[dict],
    *,
    chunk_size: int,
    additional_parent_task_ids=(),
) -> dict[int, int]:
    """先锁需要收口的父上下文，避免持账号/子 Task 再反向等待父 Run。"""
    from core.storage.operations.bulk_retry_candidates import _ParentChanged, _mapping

    ids = sorted(int(spec["task_id"]) for spec in specs)
    additional = {int(value) for value in additional_parent_task_ids}
    observed = {}
    with conn.cursor() as cur:
        for offset in range(0, len(ids), chunk_size):
            orm_result = orm.execute(
                cur,
                select(
                    Task.id,
                    Task.task_type,
                    Task.parent_task_id,
                    Task.last_run_id,
                    Task.source_system,
                    Task.batch_id,
                    Task.data,
                    Run.data.label("run_data"),
                )
                .outerjoin(Run, Run.id == Task.last_run_id)
                .where(Task.id.in_(ids[offset : offset + chunk_size]))
                .order_by(Task.id),
            )
            observed.update({int(row["id"]): dict(row) for row in orm_result.fetchall()})
        parent_ids = sorted(
            additional | {int(row["parent_task_id"]) for row in observed.values() if row["parent_task_id"]}
        )
        password_ids = sorted(
            str(row["id"]) for row in observed.values() if row["task_type"] == "password_setup"
        )
        if not parent_ids and not password_ids:
            return {}
        parents = {}
        for offset in range(0, max(len(parent_ids), len(password_ids)), chunk_size):
            orm_result = orm.execute(
                cur,
                select(
                    Task.id,
                    Task.task_type,
                    Task.parent_task_id,
                    Task.last_run_id,
                    Task.source_system,
                    Task.batch_id,
                    Task.data,
                    Run.data.label("run_data"),
                )
                .outerjoin(Run, Run.id == Task.last_run_id)
                .where(
                    or_(
                        Task.id.in_(parent_ids[offset : offset + chunk_size]),
                        and_(
                            Task.task_type == "registration_resume",
                            Run.data.has_key("completion_handoff"),
                            Run.data["completion_handoff"]["task_id"].astext.in_(
                                password_ids[offset : offset + chunk_size]
                            ),
                        ),
                    )
                )
                .order_by(Task.id),
            )
            parents.update({int(row["id"]): dict(row) for row in orm_result.fetchall()})
        if not parents:
            return {}
        registrations = [
            row
            for task_id, row in parents.items()
            if task_id in additional
            or (
                row["task_type"] == "registration_resume"
                and _mapping(row.get("run_data")).get("completion_handoff")
            )
            or (
                row["source_system"] == "registration_chains"
                and any(
                    int(child.get("parent_task_id") or 0) == task_id
                    and _mapping(child.get("data")).get("registration_completion") is True
                    for child in observed.values()
                )
            )
        ]
        batches = sorted({int(row["batch_id"]) for row in registrations if row["batch_id"]})
        if batches:
            cur.execute(
                f"""INSERT INTO {common._table("operation_projection_queue")}
                    (batch_id,reason,source_system,source_id,status,requested_at,available_at)
                SELECT id,'registration_completion','registration_completion','','queued',now(),now()
                FROM unnest(%s::bigint[]) AS batch(id) ORDER BY id
                ON CONFLICT(batch_id) DO NOTHING""",
                (batches,),
            )
            cur.execute(
                f"SELECT id FROM {common._table('operation_projection_queue')} WHERE batch_id=ANY(%s) ORDER BY batch_id FOR UPDATE",
                (batches,),
            )
            cur.fetchall()
            cur.execute(
                "SELECT pg_advisory_xact_lock(id) FROM unnest(%s::bigint[]) AS batch(id) ORDER BY id",
                (batches,),
            )
            cur.fetchall()
            cur.execute(
                f"SELECT id FROM {common._table('operation_batches')} WHERE id=ANY(%s) ORDER BY id FOR NO KEY UPDATE",
                (batches,),
            )
            cur.fetchall()
        expected = {task_id: int(row.get("last_run_id") or 0) for task_id, row in parents.items()}
        run_ids = sorted({value for value in expected.values() if value})
        if run_ids:
            cur.execute(
                f"SELECT id FROM {common._table('operation_runs')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE",
                (run_ids,),
            )
            cur.fetchall()
        # 不等待旧单项 retry 的 Task→account 锁；冲突整波回滚重读。
        cur.execute(
            f"SELECT id,last_run_id FROM {common._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id FOR UPDATE SKIP LOCKED",
            (sorted(parents),),
        )
        locked = {int(row["id"]): int(row.get("last_run_id") or 0) for row in cur.fetchall()}
        if locked != expected:
            raise _ParentChanged()
        return expected
