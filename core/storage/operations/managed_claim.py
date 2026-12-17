"""受管认领的锁内快照和精确运行事实更新；仅供存储事务内部复用。"""
from dataclasses import dataclass

from sqlalchemy import exists, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.operations import bulk_execution
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationProjectionOutbox as Outbox,
    OperationRunLink as Link,
    OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationRun as Run


@dataclass(frozen=True)
class _ClaimContext:
    target: dict
    account: dict | None
    task: dict | None


def _lock_context(conn, run_id: int) -> _ClaimContext | None:
    """沿 controls→target→account→Task 取锁，不向业务层暴露锁内快照。"""
    from core.storage.operations import bulk

    if not bulk_execution.managed_identity(conn, run_id):
        return None
    target = bulk.ensure_managed_claim(conn, run_id)
    if not target:
        return None
    account, task = bulk_execution.lock_run_account_then_task(conn, run_id, claim=True)
    return _ClaimContext(target, account, task)


def _record_claim(conn, context: _ClaimContext, run_id: int, execution_id: str) -> int:
    """精确认领事实已在本事务落库，活动 Run 本身证明账号链不能提前关闭。"""
    from core.storage.operations import bulk_runtime

    target_id = int(context.target["id"])
    if context.target["admission_state"] in ("not_executed", "cancelled"):
        # 保留历史异常数据中 admission_state 对链状态的优先级。
        return bulk_runtime.record_managed_change(conn, target_id)
    active_claim = exists(select(Link.id).join(Run, Run.id == Link.run_id).where(
        Link.target_round_id == Target.id, Link.run_id == int(run_id),
        Link.relation.in_(bulk_runtime.OWNED), Run.execution_id == str(execution_id),
        Run.status.in_(("running", "settling")),
    ))
    with conn.cursor() as cur:
        row = orm.execute(cur, update(Target).where(Target.id == target_id, active_claim).values(
            source_revision=Target.source_revision + 1, chain_state="started",
            chain_started_at=func.coalesce(Target.chain_started_at, func.now()),
            chain_closed_at=None,
        ).returning(Target.source_revision)).fetchone()
        if not row:
            raise RuntimeError("受管认领缺少精确活动执行事实")
        revision = int(row["source_revision"])
        orm.execute(cur, insert(Outbox).values(
            event_key=f"bulk_target:target_round:{target_id}:{revision}:fact_changed",
            consumer_kind="bulk_target", target_round_id=target_id, source_kind="target_round",
            source_id=target_id, source_revision=revision, event_kind="fact_changed",
        ).on_conflict_do_nothing(index_elements=[Outbox.event_key]))
        return revision
