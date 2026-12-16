"""在调用方事务中集合取消精确 Run 快照，不执行强制结算。"""
from __future__ import annotations

import json
import uuid

from psycopg.pq import TransactionStatus

from core.bulk_operations import execution as bulk_execution
from core.storage.orm.array_predicates import array_member
from core.storage import records
from core.storage.operations import bulk_retry_projection, bulk_runtime, common
from sqlalchemy import BigInteger, Boolean, Integer, Text, bindparam, case, cast, column, func, select, true, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_bulk_models import OperationRunLink as RunLink, OperationTargetRound as TargetRound
from core.storage.orm.operation_commands import columns, jsonb_object, rows
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import row_session

_CHUNK_SIZE = 500


def cancel_runs_many(conn, requests: list[dict]) -> dict[int, dict | None]:
    """调用方负责目标资格；本层保持 request_run_cancel 的精确 CAS 与事实。"""
    if not requests:
        return {}
    expected_runs = {int(item["id"]): item for item in requests}
    runs_table = common._table("operation_runs")
    tasks_table = common._table("operation_tasks")
    ids = sorted(expected_runs)
    if conn.info.transaction_status == TransactionStatus.IDLE:
        # 先开启调用方事务，让内层 transaction() 只释放保存点，保留调用方提交权。
        conn.execute("BEGIN")
    with conn.transaction(), conn.cursor() as cur:
        managed = []
        if bulk_runtime._enabled():
            # 与旧 fact_update 一样只按精确 owned link 归属，不检查批次控制资格。
            # 所有 target 锁先于账号/Task/Run，避免与受管执行形成倒序锁。
            from core.storage.operations.bulk_common import OWNED

            managed = rows(conn, select(TargetRound.id.label("target_round_id"), Run.id.label("run_id"), Run.account_id, Run.task_id).select_from(
                RunLink,
            ).join(TargetRound, TargetRound.id == RunLink.target_round_id).join(Run, Run.id == RunLink.run_id).where(
                array_member(Run.id, ids), RunLink.relation.in_(OWNED), Run.data["bulk_target_round_id"].astext.op("~")("^[0-9]*[1-9][0-9]*$"),
            ).order_by(TargetRound.id, Run.id).with_for_update(of=TargetRound))
            managed_accounts = sorted({row["account_id"] for row in managed if row["account_id"]})
            if managed_accounts:
                account = record_model(records.ACCOUNTS)
                with row_session(conn) as session:
                    session.execute(select(account.id).where(array_member(account.id, managed_accounts)).order_by(account.id).with_for_update()).all()
            if managed:
                rows(conn, select(Task.id).where(array_member(Task.id, sorted({row["task_id"] for row in managed}))).order_by(Task.id).with_for_update())
        current = {row["id"]: row for row in rows(conn, select(*columns(Run)).where(array_member(Run.id, ids)).order_by(Run.id).with_for_update())}
        candidates = [
            {"run_id": run_id, "expected_status": str(expected_runs[run_id]["expected_status"]),
             "event_uuid": uuid.uuid4().hex,
             "reason": common._text(expected_runs[run_id]["reason"], 500),
             "message": common._text(expected_runs[run_id]["reason"], 1400)}
            for run_id in ids if run_id in current
            and current[run_id]["status"] == str(expected_runs[run_id]["expected_status"])
            and current[run_id]["status"] not in common._TERMINAL_STATUSES
        ]
        changed = []
        if candidates:
            # 同一 Task 跨块时只由全波最大的 Run 投影一次，保持原 DISTINCT ON
            # 的 status/completed_at 语义，避免前块 queued 提前写入完成时间。
            task_winners = {current[item["run_id"]]["task_id"]: item["run_id"] for item in candidates}
            for item in candidates:
                item["project_task"] = task_winners[current[item["run_id"]]["task_id"]] == item["run_id"]
            for offset in range(0, len(candidates), _CHUNK_SIZE):
                cur.execute(
                    f"""WITH input AS (
                    SELECT * FROM jsonb_to_recordset(%s::jsonb)
                    AS item(run_id bigint,expected_status text,event_uuid text,reason text,message text,project_task boolean)
                ), previous AS MATERIALIZED (
                    SELECT r.*,input.event_uuid,input.reason,input.message,input.project_task FROM {runs_table} r
                    JOIN input ON input.run_id=r.id AND r.status=input.expected_status
                ), changed AS (
                    UPDATE {runs_table} r
                    SET status=CASE WHEN previous.status='queued' THEN 'cancelled' ELSE 'cancelling' END,
                        cancel_requested_at=COALESCE(r.cancel_requested_at,now()),cancel_reason=previous.reason,
                        heartbeat_at=now(),
                        completed_at=CASE WHEN previous.status='queued' THEN now() ELSE r.completed_at END
                    FROM previous WHERE r.id=previous.id
                    RETURNING r.id,r.task_id,r.status,r.batch_id,r.source_system,r.account_id,r.started_at,r.data,
                              previous.status AS previous_status,previous.event_uuid,previous.message,previous.project_task
                ), task_changes AS (
                    SELECT task_id,status FROM changed WHERE project_task
                ), task_updates AS (
                    UPDATE {tasks_table} task SET status=change.status,
                        current_stage=CASE WHEN change.status='cancelled' THEN 'complete' ELSE 'cancelling' END,
                        updated_at=now(),
                        completed_at=CASE WHEN change.status='cancelled' THEN now() ELSE task.completed_at END
                    FROM task_changes change WHERE task.id=change.task_id
                ), lease_updates AS (
                    UPDATE {common._table('account_operation_leases')} lease SET cancel_requested_at=now()
                    FROM changed WHERE lease.run_id=changed.id
                ), events AS (
                    INSERT INTO {common._table('operation_events')}
                        (event_uuid,task_id,run_id,source_system,source_id,level,stage,event_type,message,detail)
                    SELECT event_uuid,task_id,id,COALESCE(NULLIF(source_system,''),'native_operations'),event_uuid,'WARNING',
                        CASE WHEN status='cancelled' THEN 'complete' ELSE 'cancelling' END,
                        'run.cancel_requested',message,
                        jsonb_build_object('previous_status',previous_status,'status',status)
                    FROM changed
                ) SELECT id,task_id,status,batch_id,account_id,started_at,data FROM changed""",
                    (json.dumps(candidates[offset:offset + _CHUNK_SIZE]),),
                )
                changed.extend(cur.fetchall())
            release = [
                {"account_id": row["account_id"], "queued_at": str(row["data"]["live_check_queued_at"])}
                for row in changed if row["status"] == "cancelled" and not row["started_at"]
                and row["data"].get("bulk_target_round_id") and row["data"].get("force_refresh") is True
                and row["data"].get("live_check_queued_at") and not row["data"].get("remote_intent")
            ]
            for offset in range(0, len(release), _CHUNK_SIZE):
                account = record_model(records.ACCOUNTS)
                item = func.jsonb_to_recordset(bindparam("cancel_release", release[offset:offset + _CHUNK_SIZE], type_=JSONB)).table_valued(
                    column("account_id", BigInteger), column("queued_at", Text),
                ).render_derived(name="item", with_types=True)
                with row_session(conn) as session:
                    session.execute(update(account).values(
                        live_check_status="cancelled", updated_at=records._now(),
                        data=account.data.op("||")(jsonb_object("live_check_ok", False, "live_check_error", "批量任务取消未开始",
                                                             "live_checked_at", cast(func.now(), Text))),
                    ).where(account.id == item.c.account_id, account.live_check_status == "queued",
                        account.data["live_check_queued_at"].astext == item.c.queued_at,
                        account.data["live_check_trigger"].astext == "manual_bulk"), execution_options={"synchronize_session": False})
            batch_ids = {row["batch_id"] for row in changed if row["batch_id"]}
            if batch_ids:
                bulk_retry_projection.refresh_batches_many(cur, batch_ids)
        if managed and changed:
            reasons = {item["run_id"]: item["reason"] for item in candidates}
            changed_ids = {
                row["id"] for row in changed if bulk_execution.cancellation_changed(
                    current[row["id"]], status=row["status"], reason=reasons[row["id"]],
                )
            }
            target_ids = sorted({row["target_round_id"] for row in managed if row["run_id"] in changed_ids})
            for offset in range(0, len(target_ids), _CHUNK_SIZE):
                bulk_runtime.record_managed_changes_many(conn, target_ids[offset:offset + _CHUNK_SIZE])
    replies = {
        row["id"]: {**{key: row[key] for key in ("id", "task_id", "status", "batch_id")},
                    "log_file": current[row["id"]].get("log_file")}
        for row in changed
    }
    for run_id in ids:
        if run_id in replies:
            continue
        row = current.get(run_id)
        if row is None:
            replies[run_id] = None
        elif row["status"] == str(expected_runs[run_id]["expected_status"]) and row["status"] in common._TERMINAL_STATUSES:
            replies[run_id] = common._row(row)
        else:
            replies[run_id] = {
                "id": run_id, "status": row["status"], "cancel_skipped": True,
                "message": "任务状态已变化，请刷新后重试",
            }
    return replies


def project_codex_cancellations(conn, codex_updates: list[dict]) -> None:
    """在已提交 Run 取消事实后，投影本波 Codex 账号状态。"""
    account = record_model(records.ACCOUNTS)
    source = func.jsonb_to_recordset(bindparam("codex_cancellations", codex_updates, type_=JSONB)).table_valued(
        column("email", Text), column("run_id", BigInteger), column("cancelled", Boolean), column("position", Integer),
    ).render_derived(name="input", with_types=True)
    matched = select(account.id).where(func.lower(account.email) == func.lower(source.c.email)).limit(1).lateral("matched")
    resolved = select(matched.c.id, source.c.run_id, source.c.cancelled).select_from(source).join(
        matched, true(),
    ).distinct(matched.c.id).order_by(matched.c.id, source.c.position.desc()).cte("resolved")
    cancelled = resolved.c.cancelled
    statement = update(account).values(
        codex_execution_status=case((cancelled, "empty"), else_="cancelling"),
        codex_active_run_id=case((cancelled, None), else_=resolved.c.run_id),
        codex_last_run_status=case((cancelled, "cancelled"), else_=account.codex_last_run_status),
        codex_status=case((account.codex_credential_state == "valid", "success"),
            (account.codex_credential_state == "pending_confirmation", "pending_confirmation"),
            (account.codex_credential_state == "deactivated", "deactivated"), (account.codex_status == "success", "success"),
            (cancelled, "stopped"), else_="retrying"), updated_at=records._now(),
        data=account.data.op("||")(jsonb_object("codex_error", "用户手动停止 Codex 补跑")),
    ).where(account.id == resolved.c.id)
    with row_session(conn) as session:
        session.execute(statement, execution_options={"synchronize_session": False})


def cancel_selected_runs(requests):
    """提交集合取消事实；账号投影仍由后续独立命令执行。"""
    with common._connect() as connection:
        return cancel_runs_many(connection, requests)


def project_selected_codex_cancellations(updates):
    with common._connect() as connection:
        project_codex_cancellations(connection, updates)
