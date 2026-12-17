"""普通新 Run 的有界集合写；只消费前阶段 RETURNING，不发布部分成功。"""
from sqlalchemy import Integer, Text, cast, column, delete, exists, func, literal, select, true, update
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionRequest as Request, ExecutionScope as Scope
from core.storage.orm.operation_bulk_models import (
    OperationProjectionOutbox as Outbox, OperationRunLink as Link, OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease


def _statement(values):
    rows = entities.recordset(values,
        text="execution_key execution_id permit_id task_type resource_family event_uuid",
        bigint="run_id task_id target_id account_id worker_pid policy_revision",
        json_fields="owner metadata scopes")
    source = select(*rows.c).cte("admission_inputs").prefix_with("MATERIALIZED")
    occupied = exists(select(Permit.permit_id).where(Permit.run_id == Lease.run_id, Permit.released_at.is_(None)))
    busy = exists(select(Lease.run_id).where(Lease.account_id == source.c.account_id,
        Lease.resource_family == source.c.resource_family, Lease.run_id != source.c.run_id,
        (Lease.expires_at > func.now()) | occupied)).correlate(source)
    guard = select(source.c.run_id, busy.label("busy")).cte("admission_guard").prefix_with("MATERIALIZED")
    claimed = update(Run).where(Run.id == source.c.run_id, Run.id == guard.c.run_id,
        Run.task_id == source.c.task_id, Run.account_id == source.c.account_id,
        Run.resource_family == source.c.resource_family, Run.status == "queued", Run.started_at.is_(None),
        Run.cancel_requested_at.is_(None), ~guard.c.busy,
    ).values(status="running", execution_id=source.c.execution_id, worker_pid=cast(source.c.worker_pid, Integer),
        next_attempt_at=None, started_at=func.now(), heartbeat_at=func.now(), progress_stage="preflight",
    ).returning(*entities.columns(Run)).cte("admission_claimed")
    task = update(Task).where(Task.id == claimed.c.task_id).values(
        status="running", current_stage="preflight", updated_at=func.now(),
    ).returning(Task.id.label("task_id"), Task.task_uuid).cte("admission_tasks")
    event = insert(Event).from_select(
        ["event_uuid", "task_id", "run_id", "source_system", "source_id", "level", "stage",
         "event_type", "message", "detail"],
        select(source.c.event_uuid, claimed.c.task_id, claimed.c.id,
            func.coalesce(func.nullif(claimed.c.source_system, ""), "native_operations"), source.c.event_uuid,
            literal("INFO"), literal("queued"), literal("run.running"), literal("任务开始执行"),
            func.jsonb_build_object()).select_from(claimed.join(task, task.c.task_id == claimed.c.task_id)
                .join(source, source.c.run_id == claimed.c.id)),
    ).returning(Event.id, Event.event_uuid, Event.task_id, Event.run_id).cte("admission_events")
    owned = exists(select(Link.id).where(Link.target_round_id == Target.id, Link.run_id == claimed.c.id,
        Link.task_id == claimed.c.task_id, Link.relation.in_(("owned_root", "owned_child", "owned_continuation")),
    )).correlate(Target, claimed)
    target = update(Target).where(Target.id == source.c.target_id, claimed.c.id == source.c.run_id,
        claimed.c.execution_id == source.c.execution_id, event.c.run_id == claimed.c.id,
        event.c.task_id == claimed.c.task_id, event.c.event_uuid == source.c.event_uuid, owned,
    ).values(source_revision=Target.source_revision + 1, chain_state="started",
        chain_started_at=func.coalesce(Target.chain_started_at, func.now()), chain_closed_at=None,
    ).returning(Target.id.label("target_id"), Target.source_revision).cte("admission_targets")
    outbox = insert(Outbox).from_select(
        ["event_key", "consumer_kind", "target_round_id", "source_kind", "source_id", "source_revision", "event_kind"],
        select(literal("bulk_target:target_round:") + cast(target.c.target_id, Text) + literal(":")
            + cast(target.c.source_revision, Text) + literal(":fact_changed"), literal("bulk_target"),
            target.c.target_id, literal("target_round"), target.c.target_id, target.c.source_revision,
            literal("fact_changed")),
    ).on_conflict_do_nothing(index_elements=[Outbox.event_key]).returning(
        Outbox.id, Outbox.target_round_id, Outbox.source_revision, Outbox.event_key, Outbox.consumer_kind,
        Outbox.source_kind, Outbox.source_id, Outbox.event_kind).cte("admission_outbox")
    permit = insert(Permit).from_select(
        ["permit_id", "execution_key", "execution_id", "run_id", "task_type", "owner", "policy_revision", "metadata"],
        select(source.c.permit_id, source.c.execution_key, claimed.c.execution_id, claimed.c.id,
            source.c.task_type, source.c.owner, source.c.policy_revision, source.c.metadata)
        .select_from(source.join(claimed, claimed.c.id == source.c.run_id)
            .join(target, target.c.target_id == source.c.target_id)
            .join(outbox, (outbox.c.target_round_id == target.c.target_id)
                & (outbox.c.source_revision == target.c.source_revision))),
    ).returning(Permit.permit_id, Permit.run_id, Permit.execution_id, Permit.execution_key, Permit.task_type,
        Permit.policy_revision, Permit.owner, Permit.metadata_payload.label("metadata")).cte("admission_permits")
    scope_source = func.jsonb_to_recordset(source.c.scopes).table_valued(
        column("kind", Text), column("key", Text), column("units", Integer), column("limit", Integer),
    ).render_derived(name="scope_input", with_types=True).lateral()
    scopes = insert(Scope).from_select(
        ["permit_id", "scope_kind", "scope_key", "units", "limit_snapshot"],
        select(permit.c.permit_id, scope_source.c.kind, scope_source.c.key,
            scope_source.c.units, scope_source.c.limit).select_from(
                source.join(permit, permit.c.permit_id == source.c.permit_id).join(scope_source, true())),
    ).returning(Scope.permit_id, Scope.scope_kind, Scope.scope_key, Scope.units, Scope.limit_snapshot).cte("admission_scopes")
    removed = delete(Request).where(Request.execution_key == source.c.execution_key,
        permit.c.permit_id == source.c.permit_id,
        exists(select(scopes.c.permit_id).where(scopes.c.permit_id == permit.c.permit_id)),
    ).returning(Request.execution_key).cte("admission_requests")
    scope_facts = select(scopes.c.permit_id, func.jsonb_agg(func.jsonb_build_object(
        "kind", scopes.c.scope_kind, "key", scopes.c.scope_key,
        "units", scopes.c.units, "limit", scopes.c.limit_snapshot)).label("facts")) \
        .group_by(scopes.c.permit_id).cte("admission_scope_facts")
    return select(source.c.run_id.label("_input_run"), guard.c.busy.label("_busy"), *claimed.c,
        task.c.task_id.label("_task"), task.c.task_uuid.label("_task_uuid"),
        event.c.run_id.label("_event_run"), event.c.task_id.label("_event_task"),
        event.c.event_uuid.label("_event_uuid"), target.c.target_id.label("_target"),
        target.c.source_revision.label("_revision"), outbox.c.id.label("_outbox"),
        outbox.c.event_key.label("_outbox_key"), outbox.c.consumer_kind.label("_outbox_consumer"),
        outbox.c.source_kind.label("_outbox_source_kind"), outbox.c.source_id.label("_outbox_source"),
        outbox.c.event_kind.label("_outbox_event"), outbox.c.source_revision.label("_outbox_revision"),
        permit.c.permit_id.label("_permit"), permit.c.run_id.label("_permit_run"),
        permit.c.execution_id.label("_permit_execution"), permit.c.execution_key.label("_permit_key"),
        permit.c.task_type.label("_permit_type"), permit.c.policy_revision.label("_permit_policy"),
        permit.c.owner.label("_permit_owner"), permit.c.metadata.label("_permit_metadata"),
        scope_facts.c.facts.label("_scopes"), removed.c.execution_key.label("_request"),
    ).select_from(source.join(guard, guard.c.run_id == source.c.run_id)
        .outerjoin(claimed, claimed.c.id == source.c.run_id)
        .outerjoin(task, task.c.task_id == source.c.task_id)
        .outerjoin(event, event.c.run_id == source.c.run_id)
        .outerjoin(target, target.c.target_id == source.c.target_id)
        .outerjoin(outbox, outbox.c.target_round_id == source.c.target_id)
        .outerjoin(permit, permit.c.permit_id == source.c.permit_id)
        .outerjoin(scope_facts, scope_facts.c.permit_id == source.c.permit_id)
        .outerjoin(removed, removed.c.execution_key == source.c.execution_key))


def _write(conn, values, *, schema):
    return entities.rows(conn, _statement(values), permit_schema=schema)


def _existing_outbox(conn, target_id, revision):
    """只有异常分支读取旧冲突行，完整匹配后才沿用旧 DO NOTHING 行为。"""
    return entities.first(conn, select(Outbox.id).where(
        Outbox.event_key == f"bulk_target:target_round:{target_id}:{revision}:fact_changed",
        Outbox.target_round_id == target_id, Outbox.source_id == target_id, Outbox.source_revision == revision,
        Outbox.consumer_kind == "bulk_target", Outbox.source_kind == "target_round", Outbox.event_kind == "fact_changed",
    )) is not None
