"""无有效许可的过期 Run 锁定、终态与租约写入。"""
from __future__ import annotations

from core.storage.orm.array_predicates import array_member
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations import common as _common
from sqlalchemy import BigInteger, bindparam, case, cast, delete, func, literal_column, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import aliased
from core.storage.orm.operation_entities import OperationRun, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease
from core.storage.orm.operation_commands import jsonb_object, operation_session, rows
from core.storage.orm.record_statements import trusted_clause

r = aliased(OperationRun, name="r")
run = aliased(OperationRun, name="run")


def _expired(model, seconds):
    return or_(model.heartbeat_at.is_(None), model.heartbeat_at < func.now() - seconds * literal_column("interval '1 second'"))


def _unowned(alias):
    # 许可可位于独立 schema，保留原精确相关 NOT EXISTS 栅栏。
    return trusted_clause(f"NOT EXISTS (SELECT 1 FROM {_common._permit_table()} p WHERE p.run_id={alias}.id AND p.released_at IS NULL)")


def lock_managed_orphans(conn, cur, stale_seconds: int) -> dict[int, dict]:
    target = cast(r.data["bulk_target_round_id"].astext, BigInteger).label("target_id")
    managed_candidates = rows(conn, select(r.id, target).where(
        r.data["bulk_target_round_id"].astext.op("~")("^[0-9]+$"),
        r.status.in_(("running", "cancelling", "settling")), _expired(r, stale_seconds), _unowned("r"),
    ).order_by(target, r.id))
    managed_targets = {}
    for candidate in managed_candidates:
        managed = bulk_execution.lock_run(bulk_fact_work(conn), int(candidate["id"]))
        if managed:
            managed_targets[int(managed["id"])] = managed
    return managed_targets


def interrupt_orphaned_runs_cur(cur, stale_seconds: int) -> list[dict]:
    intent = run.data["remote_intent"]
    receipt = func.coalesce(intent["receipt_state"].astext, intent["state"].astext, "started")
    unknown = (intent["kind"].astext == "remote_write") & receipt.not_in(("rejected", "not_submitted"))
    prior = func.coalesce(run.result_summary, bindparam("empty_orphan_summary", {}, type_=JSONB))
    cause = func.coalesce(run.result_summary["cause_code"].astext, "worker_interrupted")
    execution = func.coalesce(run.execution_id, "")
    uncertain_summary = jsonb_object(
        "outcome", "request_unknown", "reconcile_required", True, "cause_code", cause,
        "execution_id", execution, "lease_owner", execution, "remote_action", intent["action"].astext,
        "remote_intent_state", receipt,
    )
    interrupted_summary = jsonb_object(
        "outcome", "interrupted", "cause_code", cause, "recovery_reason", "worker_restart",
    )
    statement = update(run).values(
        status=case((unknown, "attention_required"), else_="interrupted"), completed_at=func.now(), heartbeat_at=func.now(),
        progress_stage="complete",
        error_message=case((unknown, "执行进程已中断，当前步骤未完成回执核验"), else_="执行进程已重启，原 attempt 中断"),
        result_summary=case((unknown, prior.op("||")(uncertain_summary)), else_=prior.op("||")(interrupted_summary)),
    ).where(run.task_id == Task.id, run.source_system.not_in(("registration_jobs", "account_action_tasks")),
        run.status.in_(("running", "cancelling", "settling")), _unowned("run"), _expired(run, stale_seconds),
        ~select(Lease.run_id).where(Lease.run_id == run.id, Lease.expires_at > func.now()).exists(),
    ).returning(run.id, run.task_id, run.account_id, run.batch_id, run.status, run.data,
                run.execution_id, Task.source_system, run.result_summary, run.error_message, Task.task_type)
    return rows(cur.connection, statement)


def release_orphaned_leases_cur(cur, run_ids: list[int]) -> None:
    if run_ids:
        with operation_session(cur.connection) as session:
            session.execute(delete(Lease).where(array_member(Lease.run_id, run_ids)), execution_options={"synchronize_session": False})
