"""在控制结算原事务内集合取消精确归属的 Run。"""

from __future__ import annotations

from core.storage.orm import closing_job_access as _mapped

from sqlalchemy import select
from core.storage.orm.array_predicates import array_member
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import OperationRunLink as Link
from core.storage.orm.operation_entities import OperationRun as Run

import uuid

from core.operations.diagnostics.adapters.aggregates import problem
from core.storage import records
from core.storage.operations import common, diagnostic_bulk
from core.storage.operations.bulk_common import ACTIVE_RUNS, OWNED, dumps, table


def cancel_owned_runs_many(conn, target_round_ids: list[int], *, reason: str) -> set[int]:
    """调用方先持 controls/target 锁；随后依次取得账号、Task、Run 锁。"""
    ids = sorted(set(target_round_ids))
    if not ids:
        return set()
    with conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            select(Link.target_round_id, Run.id, Run.account_id, Run.task_id)
            .join(Run, Run.id == Link.run_id)
            .where(array_member(Link.target_round_id, ids), Link.relation.in_(OWNED), Run.status.in_(ACTIVE_RUNS))
            .order_by(Run.task_id, Run.id),
        )
        linked = list(orm_result.fetchall())
        if not linked:
            return set()
        account_ids = sorted({row["account_id"] for row in linked if row["account_id"]})
        if account_ids:
            _mapped_result = _mapped.registration(
                cur,
                _mapped.select(_mapped.Account.id)
                .where(_mapped.any_values(_mapped.Account.id, account_ids))
                .order_by(_mapped.Account.id)
                .with_for_update(),
            )
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Task.id)
            .where(_mapped.any_values(_mapped.Task.id, sorted({row["task_id"] for row in linked})))
            .order_by(_mapped.Task.id)
            .with_for_update(),
        )
        _mapped_result = _mapped.operation(
            cur,
            _mapped.select(_mapped.Run.id, _mapped.Run.status)
            .where(_mapped.any_values(_mapped.Run.id, sorted({row["id"] for row in linked})))
            .order_by(_mapped.Run.task_id, _mapped.Run.id)
            .with_for_update(),
        )
        active = {row["id"] for row in _mapped_result.fetchall() if row["status"] in ACTIVE_RUNS}
        if not active:
            return {row["target_round_id"] for row in linked}
        selected = [{"run_id": run_id, "event_uuid": uuid.uuid4().hex} for run_id in sorted(active)]
        # 一个 statement 写 Run/Task/lease/event，失败时由控制事务整体回滚。
        cur.execute(
            f"""WITH input AS (
                SELECT * FROM jsonb_to_recordset(%s::jsonb) AS item(run_id bigint,event_uuid text)
            ), previous AS MATERIALIZED (
                SELECT r.*,input.event_uuid FROM {table("operation_runs")} r
                JOIN input ON input.run_id=r.id
            ), changed AS (
                UPDATE {table("operation_runs")} r
                SET status=CASE WHEN p.status='queued' THEN 'cancelled' ELSE 'cancelling' END,
                    cancel_requested_at=COALESCE(r.cancel_requested_at,now()),cancel_reason=%s,
                    heartbeat_at=now(),completed_at=CASE WHEN p.status='queued' THEN now() ELSE r.completed_at END
                FROM previous p WHERE r.id=p.id
                RETURNING r.id,r.task_id,r.account_id,r.status,r.source_system,r.started_at,r.data,
                          p.status AS previous_status,p.event_uuid
            ), task_changes AS (
                SELECT DISTINCT ON (task_id) task_id,status FROM changed ORDER BY task_id,id DESC
            ), task_updates AS (
                UPDATE {table("operation_tasks")} t SET
                    status=task_changes.status,
                    current_stage=CASE WHEN task_changes.status='cancelled' THEN 'complete' ELSE 'cancelling' END,
                    updated_at=now(),
                    completed_at=CASE WHEN task_changes.status='cancelled' THEN now() ELSE t.completed_at END
                FROM task_changes WHERE t.id=task_changes.task_id
            ), lease_updates AS (
                UPDATE {table("account_operation_leases")} lease SET cancel_requested_at=now()
                FROM changed WHERE lease.run_id=changed.id
            ), events AS (
                INSERT INTO {table("operation_events")}
                    (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
                SELECT event_uuid,task_id,id,COALESCE(NULLIF(source_system,''),'native_operations'),event_uuid,
                    'WARNING',CASE WHEN status='cancelled' THEN 'complete' ELSE 'cancelling' END,
                    'run.cancel_requested',%s,
                    jsonb_build_object('previous_status',previous_status,'status',status)
                FROM changed
            )
            SELECT id,account_id,status,source_system,started_at,data FROM changed""",
            (dumps(selected), common._text(reason, 500), common._text(reason, 1400)),
        )
        changed = list(cur.fetchall())
        cancelled = [run for run in changed if run["status"] == "cancelled"]
        if cancelled:
            observation = {"primary": problem("user.interrupted", component="operator")}
            diagnostic_bulk.write_terminal_run_diagnostics_cur(
                cur,
                observations={run["id"]: observation for run in cancelled},
                source_systems=tuple({run["source_system"] for run in cancelled}),
                include_legacy=False,
            )
        release = []
        for run in changed:
            data = run.get("data") or {}
            queued_at = data.get("live_check_queued_at")
            if (
                data.get("bulk_target_round_id")
                and data.get("force_refresh") is True
                and queued_at
                and run["status"] == "cancelled"
                and not run["started_at"]
                and not data.get("remote_intent")
            ):
                release.append({"account_id": run["account_id"], "queued_at": str(queued_at)})
        if release:
            item = _mapped.recordset(release, bigint="account_id", text="queued_at")
            _mapped.registration(
                cur,
                _mapped.update(_mapped.Account)
                .values(
                    live_check_status="cancelled",
                    updated_at=records._now(),
                    data=_mapped.Account.data.op("||")(
                        _mapped.func.jsonb_build_object(
                            _mapped.cast("live_check_ok", _mapped.Text),
                            False,
                            _mapped.cast("live_check_error", _mapped.Text),
                            _mapped.cast("批量任务取消未开始", _mapped.Text),
                            _mapped.cast("live_checked_at", _mapped.Text),
                            _mapped.cast(_mapped.func.now(), _mapped.Text),
                        )
                    ),
                )
                .where(
                    _mapped.Account.id == item.c.account_id,
                    _mapped.Account.live_check_status == "queued",
                    _mapped.Account.data["live_check_queued_at"].astext == item.c.queued_at,
                    _mapped.Account.data["live_check_trigger"].astext == "manual_bulk",
                ),
            )
        return {row["target_round_id"] for row in linked}
