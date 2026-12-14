"""受管 Run 延续归属、账号链状态与持久投影通知。"""

from __future__ import annotations

from sqlalchemy import select, update, insert
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationTargetRound as Target,
    OperationRunLink as Link,
)
from core.storage.orm.operation_entities import OperationRun as Run


def inherit_managed_run(
    conn,
    run_id: int,
    *,
    source_run_id: int | None = None,
    parent_task_id: int | None = None,
    step_key: str | None = None,
) -> dict | None:
    from core.storage.operations import bulk_runtime as runtime

    if not runtime._enabled():
        return None
    with conn.cursor() as cur:
        if source_run_id is None:
            # 只有来源Task仍只有一个活动归属时才接受；绝不按邮箱或时间猜测。
            orm_result = orm.execute(
                cur,
                select(Link.run_id)
                .join(Target, Target.id == Link.target_round_id)
                .where(
                    Link.task_id == parent_task_id,
                    Link.relation.in_(runtime.OWNED),
                    Target.chain_state != "closed",
                )
                .order_by(Link.execution_generation.desc())
                .limit(2),
            )
            refs = list(orm_result.fetchall())
            if not refs:
                return None
            source_run_id = refs[0]["run_id"]
        target = runtime.lock_managed_target(conn, source_run_id)
        if not target:
            return None
        orm_result = orm.execute(cur, select(Run.task_id).where(Run.id == run_id))
        run = orm_result.fetchone()
        if not run:
            raise runtime.BulkError("managed_run_missing", "新执行不存在", 500)
        orm_result = orm.execute(
            cur, orm.all_columns(Link).where(Link.run_id == run_id, Link.relation.in_(runtime.OWNED))
        )
        existing = orm_result.fetchone()
        if existing:
            if existing["target_round_id"] != target["id"]:
                raise runtime.BulkError("managed_ownership_conflict", "执行已属于其他目标", 500)
            return dict(existing)
        if target["chain_state"] == "closed":
            raise runtime.BulkError("bulk_chain_closed", "已关闭账号链不能追加自动执行")
        generation = target["next_execution_generation"]
        relation = "owned_child" if parent_task_id else "owned_continuation"
        orm_result = orm.execute(
            cur,
            insert(Link)
            .values(
                target_round_id=target["id"],
                task_id=run["task_id"],
                run_id=run_id,
                task_id_snapshot=run["task_id"],
                run_id_snapshot=run_id,
                step_key=step_key or "continuation",
                execution_generation=generation,
                relation=relation,
            )
            .returning(*orm.columns(Link)),
        )
        result = dict(orm_result.fetchone())
        orm_result = orm.execute(
            cur,
            update(Target)
            .values(next_execution_generation=Target.next_execution_generation + 1)
            .where(Target.id == target["id"]),
        )
        orm_result = orm.execute(cur, update(Run).values(batch_id=target["batch_id"]).where(Run.id == run_id))
        runtime.record_managed_change(conn, target["id"])
        return result
