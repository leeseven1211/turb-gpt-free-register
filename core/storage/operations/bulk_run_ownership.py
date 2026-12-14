"""受管 Run 延续归属、账号链状态与持久投影通知。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, func, case, and_, or_, cast, Text, literal
from sqlalchemy.dialects.postgresql import insert as pg_insert
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationTargetRound as Target,
    OperationRunLink as Link,
    OperationProjectionOutbox as Outbox,
)
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run


from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency


from core.storage.operations.bulk_run_inheritance import inherit_managed_run as inherit_managed_run


def record_managed_change(conn, target_round_id: int, *, event_kind: str = "fact_changed") -> int:
    """调用方必须已持target锁；与业务事实同事务追加持久投影事件。"""
    from core.storage.operations import bulk_runtime as runtime

    with conn.cursor() as cur:
        target = runtime.require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Target))
            .where(_mapped.Target.id == target_round_id)
            .with_for_update(),
        )
        orm_result = orm.execute(
            cur,
            select(
                Run.id,
                Run.status,
                Run.started_at,
                Run.result_summary,
                Link.relation,
                Link.execution_generation,
            )
            .select_from(Link)
            .join(Run, Run.id == Link.run_id)
            .where(Link.target_round_id == target_round_id, Link.relation.in_(runtime.OWNED)),
        )
        runs = list(orm_result.fetchall())
        started = target["chain_started_at"] is not None or any(
            x["started_at"] is not None
            or x["status"] in ("running", "waiting", "cancelling", "settling", "stopping")
            for x in runs
        )
        active = any(x["status"] in runtime.ACTIVE_RUNS for x in runs)
        orm_result = orm.execute(
            cur,
            select(Dependency.status, Dependency.payload["parent_run_id"].astext.label("parent_run_id"))
            .join(
                Task,
                and_(
                    Task.source_system == Dependency.parent_source_system,
                    or_(
                        Task.source_id == Dependency.parent_source_id,
                        and_(
                            Dependency.parent_source_system == "webui_runtime",
                            cast(Task.id, Text) == Dependency.parent_source_id,
                        ),
                    ),
                ),
            )
            .join(Link, and_(Link.task_id == Task.id, Link.target_round_id == target_round_id))
            .where(
                or_(
                    Dependency.payload["parent_run_id"].astext.is_(None),
                    Dependency.payload["parent_run_id"].astext == cast(Link.run_id_snapshot, Text),
                )
            ),
        )
        dependency_rows = list(orm_result.fetchall())
        dependencies = any(item["status"] in ("waiting", "ready", "running") for item in dependency_rows)
        roots = [item for item in runs if item["relation"] in ("owned_root", "owned_continuation")]
        latest = max(roots, key=lambda item: item["execution_generation"]) if roots else None
        if latest and (latest.get("result_summary") or {}).get("awaiting_steps"):
            # 父Run先落partial、再登记handoff，崩溃或快速子任务不得提前关闭账号链。
            completed = any(
                item["status"] == "completed" and item["parent_run_id"] == str(latest["id"])
                for item in dependency_rows
            )
            dependencies = dependencies or not completed
        closed = (bool(runs) and not active and not dependencies) or target["admission_state"] in (
            "not_executed",
            "cancelled",
        )
        state = "closed" if closed else "started" if started else target["chain_state"]
        orm_result = orm.execute(
            cur,
            update(Target)
            .values(
                source_revision=Target.source_revision + 1,
                chain_state=state,
                chain_started_at=case(
                    (literal(started), func.coalesce(Target.chain_started_at, func.now())),
                    else_=Target.chain_started_at,
                ),
                chain_closed_at=case(
                    (literal(closed), func.coalesce(Target.chain_closed_at, func.now())), else_=None
                ),
            )
            .where(Target.id == target_round_id)
            .returning(Target.source_revision),
        )
        revision = int(orm_result.fetchone()["source_revision"])
        orm_result = orm.execute(
            cur,
            pg_insert(Outbox)
            .values(
                event_key=f"bulk_target:target_round:{target_round_id}:{revision}:{event_kind}",
                consumer_kind="bulk_target",
                target_round_id=target_round_id,
                source_kind="target_round",
                source_id=target_round_id,
                source_revision=revision,
                event_kind=event_kind,
            )
            .on_conflict_do_nothing(index_elements=[Outbox.event_key]),
        )
        return revision


def record_managed_changes_many(
    conn, target_round_ids, *, event_kind: str = "fact_changed"
) -> dict[int, int]:
    """调用方先持 controls/target 锁；集合写入同一事务的链事实及持久通知。"""
    from core.storage.operations import bulk_runtime as runtime

    ids = sorted({int(value) for value in target_round_ids})
    if not ids:
        return {}
    with conn.cursor() as cur:
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Target))
            .where(_mapped.any_values(_mapped.Target.id, ids))
            .order_by(_mapped.Target.id)
            .with_for_update(),
        )
        targets = list(_mapped_result.fetchall())
        if len(targets) != len(ids):
            raise runtime.BulkError("managed_target_missing", "批量目标不存在", 404)
        orm_result = orm.execute(
            cur,
            select(
                Link.target_round_id,
                Run.id,
                Run.status,
                Run.started_at,
                Run.result_summary,
                Link.relation,
                Link.execution_generation,
            )
            .join(Run, Run.id == Link.run_id)
            .where(array_member(Link.target_round_id, ids), Link.relation.in_(runtime.OWNED)),
        )
        owned = runtime.defaultdict(list)
        for row in orm_result.fetchall():
            owned[row["target_round_id"]].append(row)
        orm_result = orm.execute(
            cur,
            select(
                Link.target_round_id,
                Dependency.status,
                Dependency.payload["parent_run_id"].astext.label("parent_run_id"),
            )
            .select_from(Dependency)
            .join(
                Task,
                and_(
                    Task.source_system == Dependency.parent_source_system,
                    or_(
                        Task.source_id == Dependency.parent_source_id,
                        and_(
                            Dependency.parent_source_system == "webui_runtime",
                            cast(Task.id, Text) == Dependency.parent_source_id,
                        ),
                    ),
                ),
            )
            .join(Link, and_(Link.task_id == Task.id, array_member(Link.target_round_id, ids)))
            .where(
                or_(
                    Dependency.payload["parent_run_id"].astext.is_(None),
                    Dependency.payload["parent_run_id"].astext == cast(Link.run_id_snapshot, Text),
                )
            ),
        )
        dependencies = runtime.defaultdict(list)
        for row in orm_result.fetchall():
            dependencies[row["target_round_id"]].append(row)
        changes = []
        for target in targets:
            runs = owned[target["id"]]
            started = target["chain_started_at"] is not None or any(
                row["started_at"] is not None
                or row["status"] in ("running", "waiting", "cancelling", "settling", "stopping")
                for row in runs
            )
            active = any(row["status"] in runtime.ACTIVE_RUNS for row in runs)
            dependency_rows = dependencies[target["id"]]
            pending = any(row["status"] in ("waiting", "ready", "running") for row in dependency_rows)
            roots = [row for row in runs if row["relation"] in ("owned_root", "owned_continuation")]
            latest = max(roots, key=lambda row: row["execution_generation"]) if roots else None
            if latest and (latest.get("result_summary") or {}).get("awaiting_steps"):
                # 与单项钩子一致：只认当前父Run对应的完成依赖，不提前关闭partial链。
                pending = pending or not any(
                    row["status"] == "completed" and row["parent_run_id"] == str(latest["id"])
                    for row in dependency_rows
                )
            closed = (bool(runs) and not active and not pending) or target["admission_state"] in (
                "not_executed",
                "cancelled",
            )
            changes.append(
                {
                    "id": target["id"],
                    "started": started,
                    "closed": closed,
                    "state": "closed" if closed else "started" if started else target["chain_state"],
                }
            )
        cur.execute(
            f"""WITH changed AS (
                UPDATE {runtime.table("operation_batch_target_rounds")} target SET
                    source_revision=target.source_revision+1,chain_state=item.state,
                    chain_started_at=CASE WHEN item.started
                        THEN COALESCE(target.chain_started_at,now()) ELSE target.chain_started_at END,
                    chain_closed_at=CASE WHEN item.closed
                        THEN COALESCE(target.chain_closed_at,now()) ELSE NULL END
                FROM jsonb_to_recordset(%s::jsonb) AS item(id bigint,state text,started boolean,closed boolean)
                WHERE target.id=item.id RETURNING target.id,target.source_revision
            ), events AS (
                INSERT INTO {runtime.table("operation_projection_outbox")}
                    (event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind)
                SELECT 'bulk_target:target_round:'||id||':'||source_revision||':'||%s,
                    'bulk_target',id,'target_round',id,source_revision,%s FROM changed
                ON CONFLICT(event_key) DO NOTHING
            ) SELECT id,source_revision FROM changed""",
            (runtime.dumps(changes), event_kind, event_kind),
        )
        return {row["id"]: row["source_revision"] for row in cur.fetchall()}
