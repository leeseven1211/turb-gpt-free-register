# -*- coding: utf-8 -*-
"""控制请求、后台结算和可恢复租约。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select, update, func, case, or_
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationTargetRound as Target,
    OperationRunLink as Link,
    OperationBatchControlCommand as ControlCommand,
)
from core.storage.orm.operation_entities import OperationRun as Run

from core.storage.operations import bulk_schema
from core.storage.operations.bulk_common import (
    BulkError,
    ACTIVE_RUNS,
    OWNED,
    add_counts,
    connect,
    table,
    guard,
    require_row,
)
from core.storage.operations.bulk_batches import _cancel_preparing
from core.storage.operations.bulk_runtime import record_managed_changes_many
from core.storage.operations.bulk_control_facts import cancel_owned_runs_many
from core.storage.operations.bulk_projection import _complete_rounds, _sync_legacy
from core.storage.operations.bulk_work_leases import (
    claim_work as claim_work,
    expire_selections as expire_selections,
    renew_work as renew_work,
)


from core.storage.operations.bulk_control_requests import request_control as request_control


def settle_control(
    command_id: int,
    *,
    cancel_run=None,
    limit: int = 100,
    owner_id: str | None = None,
    fence: int | None = None,
) -> dict:
    bulk_schema.init()
    # 先结算隐式名单，释放投影锁后再进入真实执行取消，禁止反向取业务锁。
    with connect() as conn, conn.cursor() as cur:
        command = orm.required(cur, orm.all_columns(ControlCommand).where(ControlCommand.id == command_id))
        if command["state"] == "completed":
            return command
        batch_id = command["batch_id"]
        guard(cur, batch_id)
        controls = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.Control))
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(),
        )
        command = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.ControlCommand))
            .where(_mapped.ControlCommand.id == command_id)
            .with_for_update(),
        )
        if owner_id is not None and (command["owner_id"] != owner_id or command["fence"] != fence):
            raise BulkError("lease_lost", "控制命令租约已失效")
        if command["state"] == "completed":
            return command
        result = orm.execute(
            cur,
            orm.all_columns(Round)
            .where(
                Round.batch_id == batch_id,
                Round.round_no <= command["through_round_no"],
                or_(command["scope_round_id"] is None, Round.id == command["scope_round_id"]),
            )
            .order_by(Round.id)
            .with_for_update(),
        )
        rounds = result.fetchall()
        delta = {"pending_submit": 0, "cancelled": 0}
        for row in rounds:
            if row["state"] == "preparing":
                _cancel_preparing(cur, row)
                continue
            if row["target_count"] is None or row["unmaterialized_bucket"] == "cancelled":
                continue
            remaining = row["target_count"] - row["materialized_count"]
            if remaining:
                # 当前视图只有仍归属本轮的未物化成员发生变化。
                cur.execute(
                    f"""WITH changed AS (
                  UPDATE {table("operation_selection_targets")} root SET current_contribution='{{"cancelled":1}}'::jsonb,
                    current_projection_revision=root.current_projection_revision+1
                  FROM {table("operation_selection_targets")} m
                  WHERE m.selection_id=%s AND m.ordinal>%s AND root.id=COALESCE(m.canonical_target_id,m.id)
                    AND COALESCE(root.latest_requested_round_id,%s)=%s
                  RETURNING root.id) SELECT count(*) AS total FROM changed""",
                    (
                        row["member_selection_id"],
                        row["materialization_cursor"],
                        controls["initial_round_id"],
                        row["id"],
                    ),
                )
                current = int(cur.fetchone()["total"])
                delta["pending_submit"] -= current
                delta["cancelled"] += current
            revised = add_counts(row["counts"], {"pending_submit": -remaining, "cancelled": remaining})
            orm_result = orm.execute(
                cur,
                update(Round)
                .values(
                    unmaterialized_bucket="cancelled",
                    counts=orm.payload(revised),
                    summary_revision=Round.summary_revision + 1,
                    state=case((Round.state == "active", "settling"), else_=Round.state),
                )
                .where(Round.id == row["id"]),
            )
        values = add_counts(controls["counts"], delta)
        orm_result = orm.execute(
            cur,
            update(Control)
            .values(
                counts=orm.payload(values),
                summary_revision=Control.summary_revision + 1,
                projected_at=func.now(),
            )
            .where(Control.batch_id == batch_id),
        )
        orm_result = orm.execute(
            cur, update(ControlCommand).values(state="settling").where(ControlCommand.id == command_id)
        )
        _complete_rounds(cur, batch_id)
        _sync_legacy(cur, batch_id, values)
        round_ids = [x["id"] for x in rounds]
    with connect() as conn, conn.cursor() as cur:
        # controls → target → 账号 → Task → Run，与准入和领域事实事务保持同一锁序。
        require_row(
            cur,
            _mapped.select(_mapped.Control.batch_id)
            .where(_mapped.Control.batch_id == batch_id)
            .with_for_update(read=True),
        )
        # 两个阶段之间可能被新owner接管；必须重读命令和游标，旧worker不得继续执行取消。
        command = require_row(
            cur,
            _mapped.select(*_mapped.columns(_mapped.ControlCommand))
            .where(_mapped.ControlCommand.id == command_id)
            .with_for_update(),
        )
        if owner_id is not None and (command["owner_id"] != owner_id or command["fence"] != fence):
            raise BulkError("lease_lost", "控制命令租约已失效")
        if command["state"] == "completed":
            return command
        result = orm.execute(
            cur,
            orm.all_columns(Target)
            .where(
                array_member(Target.round_id, round_ids),
                Target.chain_state != "closed",
                or_(command["action"] == "request_stop", Target.chain_started_at.is_(None)),
                Target.id > command["settlement_cursor"],
            )
            .order_by(Target.id)
            .limit(max(1, min(100, limit)))
            .with_for_update(),
        )
        targets = result.fetchall()
        target_ids = [target["id"] for target in targets]
        if targets:
            reason = "批量任务请求停止" if command["action"] == "request_stop" else "批量任务取消未开始"
            if cancel_run is None:
                active_targets = cancel_owned_runs_many(conn, target_ids, reason=reason)
            else:
                # 保留显式回调扩展点；默认本地取消始终使用上面的集合事务。
                orm_result = orm.execute(
                    cur,
                    select(Link.target_round_id, Link.run_id)
                    .join(Run, Run.id == Link.run_id)
                    .where(
                        array_member(Link.target_round_id, target_ids),
                        Link.relation.in_(OWNED),
                        Run.status.in_(ACTIVE_RUNS),
                    )
                    .order_by(Link.task_id, Link.run_id),
                )
                links = list(orm_result.fetchall())
                active_targets = {row["target_round_id"] for row in links}
                from core.storage.operations.bulk_control_work import control_scope

                with control_scope(conn) as work:
                    for link in links:
                        cancel_run(link["run_id"], reason=reason, conn=work)
            without_runs = [target_id for target_id in target_ids if target_id not in active_targets]
            if without_runs:
                orm_result = orm.execute(
                    cur,
                    update(Target)
                    .values(admission_state="cancelled", reason_code="batch_cancelled")
                    .where(array_member(Target.id, without_runs)),
                )
            record_managed_changes_many(conn, target_ids)
        if targets:
            orm_result = orm.execute(
                cur,
                update(ControlCommand)
                .values(settlement_cursor=targets[-1]["id"], owner_id=None, lease_until=None)
                .where(ControlCommand.id == command_id)
                .returning(*orm.columns(ControlCommand)),
            )
        else:
            orm_result = orm.execute(
                cur,
                update(ControlCommand)
                .values(state="completed", completed_at=func.now(), owner_id=None, lease_until=None)
                .where(ControlCommand.id == command["id"])
                .returning(*orm.columns(ControlCommand)),
            )
        return dict(orm_result.fetchone())
