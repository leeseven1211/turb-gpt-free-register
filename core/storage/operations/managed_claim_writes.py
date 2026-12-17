"""单个受管认领的依赖写入；沿用既有事务和已取得的行锁。"""
from uuid import uuid4

from sqlalchemy import Text, and_, bindparam, cast, exists, func, literal, select, true, update
from sqlalchemy.dialects.postgresql import JSONB, insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_bulk_models import (
    OperationProjectionOutbox as Outbox, OperationRunLink as Link, OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease

def _statement(run, target_id, *, execution_id, worker_pid, started_at):
    """各阶段只消费前阶段 RETURNING，避免同语句快照重读旧 Run 状态。"""
    account_id = int(run.get("account_id") or 0)
    occupied = exists(select(Permit.permit_id).where(
        Permit.run_id == Lease.run_id, Permit.released_at.is_(None),
    ))
    busy = exists(select(Lease.run_id).where(
        Lease.account_id == account_id,
        Lease.resource_family == str(run.get("resource_family") or "openai_interactive"),
        Lease.run_id != int(run["id"]), (Lease.expires_at > func.now()) | occupied,
    )) if account_id else literal(False)
    guard = select(literal(int(run["id"])).label("run_id"), busy.label("busy")) \
        .cte("claim_guard").prefix_with("MATERIALIZED")
    claimed = update(Run).where(
        Run.id == guard.c.run_id, Run.status == "queued", Run.cancel_requested_at.is_(None), ~guard.c.busy,
    ).values(status="running", execution_id=str(execution_id), worker_pid=int(worker_pid),
        next_attempt_at=None, started_at=started_at, heartbeat_at=func.now(), progress_stage="preflight",
    ).returning(*entities.columns(Run)).cte("claimed_run")
    task = update(Task).where(Task.id == claimed.c.task_id).values(
        status="running", current_stage="preflight", updated_at=func.now(),
    ).returning(Task.id.label("task_id")).cte("claimed_task")
    event_uuid = uuid4().hex
    event = insert(Event).from_select(
        ["event_uuid", "task_id", "run_id", "source_system", "source_id", "level", "stage",
         "event_type", "message", "detail"],
        select(literal(event_uuid), claimed.c.task_id, claimed.c.id,
            func.coalesce(func.nullif(claimed.c.source_system, ""), "native_operations"), literal(event_uuid),
            literal("INFO"), literal("queued"), literal("run.running"), literal("任务开始执行"),
            bindparam("claim_detail", {}, type_=JSONB)).select_from(claimed.join(task, task.c.task_id == claimed.c.task_id)),
    ).returning(Event.id.label("event_id"), Event.run_id,
                literal(int(target_id)).label("target_id")).cte("claim_event")
    owned = exists(select(Link.id).where(
        Link.target_round_id == Target.id, Link.run_id == claimed.c.id,
        Link.task_id == claimed.c.task_id, Link.relation.in_(("owned_root", "owned_child", "owned_continuation")),
    ).correlate(Target, claimed))
    target = update(Target).where(
        Target.id == int(target_id), claimed.c.id == int(run["id"]), Target.id == event.c.target_id,
        claimed.c.execution_id == str(execution_id), claimed.c.status == "running",
        event.c.run_id == claimed.c.id, owned,
    ).values(source_revision=Target.source_revision + 1, chain_state="started",
        chain_started_at=func.coalesce(Target.chain_started_at, func.now()), chain_closed_at=None,
    ).returning(Target.id.label("target_id"), Target.source_revision).cte("claim_target")
    outbox = insert(Outbox).from_select(
        ["event_key", "consumer_kind", "target_round_id", "source_kind", "source_id", "source_revision", "event_kind"],
        select(literal("bulk_target:target_round:") + cast(target.c.target_id, Text) + literal(":")
            + cast(target.c.source_revision, Text) + literal(":fact_changed"), literal("bulk_target"),
            target.c.target_id, literal("target_round"), target.c.target_id, target.c.source_revision,
            literal("fact_changed")),
    ).on_conflict_do_nothing(index_elements=[Outbox.event_key]).returning(Outbox.id).cte("claim_outbox")
    return select(guard.c.busy.label("_claim_busy"), *claimed.c, target.c.source_revision.label("_claim_revision")) \
        .select_from(guard.outerjoin(claimed, true()).outerjoin(target, true())).add_cte(outbox)


def _claim_running(conn, context, run, *, execution_id, worker_pid, started_at):
    """一次写入返回完整 Run；任何后继事实缺失都交给原保存点完整回滚。"""
    from core.storage.operations.permits import ClaimUnavailable

    row = entities.first(conn, _statement(run, int(context.target["id"]),
        execution_id=execution_id, worker_pid=worker_pid, started_at=started_at))
    if row.pop("_claim_busy"):
        raise ClaimUnavailable("account_busy")
    revision = row.pop("_claim_revision")
    if row.get("id") is None:
        return None
    if revision is None:
        raise RuntimeError("受管认领的依赖写入缺少任务或精确目标事实")
    return row
