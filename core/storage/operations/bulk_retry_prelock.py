"""原生批量重跑的父上下文预锁、候选校验和待写入 Run 数据。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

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
            batch = _mapped.func.unnest(batches, type_=_mapped.Batch.id.type).column_valued("id")
            _mapped.operation(
                cur,
                _mapped.insert(_mapped.Queue)
                .from_select(
                    [
                        "batch_id",
                        "reason",
                        "source_system",
                        "source_id",
                        "status",
                        "requested_at",
                        "available_at",
                    ],
                    _mapped.select(
                        batch,
                        _mapped.cast("registration_completion", _mapped.Text),
                        _mapped.cast("registration_completion", _mapped.Text),
                        _mapped.cast("", _mapped.Text),
                        _mapped.cast("queued", _mapped.Text),
                        _mapped.func.now(),
                        _mapped.func.now(),
                    ).order_by(batch),
                )
                .on_conflict_do_nothing(index_elements=[_mapped.Queue.batch_id]),
            )
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Queue.id)
                .where(_mapped.any_values(_mapped.Queue.batch_id, batches))
                .order_by(_mapped.Queue.batch_id)
                .with_for_update(),
            )
            _mapped_result.fetchall()
            cur.execute(
                "SELECT pg_advisory_xact_lock(id) FROM unnest(%s::bigint[]) AS batch(id) ORDER BY id",
                (batches,),
            )
            cur.fetchall()
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Batch.id)
                .where(_mapped.any_values(_mapped.Batch.id, batches))
                .order_by(_mapped.Batch.id)
                .with_for_update(key_share=True),
            )
            _mapped_result.fetchall()
        expected = {task_id: int(row.get("last_run_id") or 0) for task_id, row in parents.items()}
        run_ids = sorted({value for value in expected.values() if value})
        if run_ids:
            _mapped_result = _mapped.operation(
                cur,
                _mapped.select(_mapped.Run.id)
                .where(_mapped.any_values(_mapped.Run.id, run_ids))
                .order_by(_mapped.Run.id)
                .with_for_update(),
            )
            _mapped_result.fetchall()
        # 不等待旧单项 retry 的 Task→account 锁；冲突整波回滚重读。
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Task.id, _mapped.Task.last_run_id)
            .where(_mapped.any_values(_mapped.Task.id, sorted(parents)))
            .order_by(_mapped.Task.id)
            .with_for_update(skip_locked=True),
        )
        locked = {int(row["id"]): int(row.get("last_run_id") or 0) for row in _mapped_result.fetchall()}
        if locked != expected:
            raise _ParentChanged()
        return expected
