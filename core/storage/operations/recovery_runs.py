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


def _orphan_conditions(model, alias, stale_seconds):
    return (
        model.source_system.not_in(("registration_jobs", "account_action_tasks")),
        model.status.in_(("running", "cancelling", "settling")),
        _unowned(alias), _expired(model, stale_seconds),
        ~select(Lease.run_id).where(Lease.run_id == model.id, Lease.expires_at > func.now()).exists(),
    )


def orphan_candidates(conn, stale_seconds, *, after, limit):
    marker = r.data["bulk_target_round_id"].astext
    target = case((marker.op("~")("^[0-9]+$"), cast(marker, BigInteger))).label("target_id")
    return rows(conn, select(r.id, target).where(
        r.id > after, *_orphan_conditions(r, "r", stale_seconds),
    ).order_by(r.id).limit(limit))


def lock_managed_orphans(conn, candidates) -> dict[int, tuple[dict, set[int]]]:
    managed_candidates = [item for item in candidates if item["target_id"] is not None]
    managed_targets: dict[int, tuple[dict, set[int]]] = {}
    for candidate in sorted(managed_candidates, key=lambda item: (item["target_id"], item["id"])):
        managed = bulk_execution.lock_run(bulk_fact_work(conn), int(candidate["id"]))
        if managed:
            _, run_ids = managed_targets.setdefault(int(managed["id"]), (managed, set()))
            run_ids.add(int(candidate["id"]))
    return managed_targets


def interrupt_orphaned_runs_cur(cur, stale_seconds: int, candidate_ids: list[int]) -> list[dict]:
    # 先按既有顺序锁受管目标，再锁 Run。等待期间可能已发放租约，下一条语句重新核验。
    rows(cur.connection, select(run.id).where(array_member(run.id, candidate_ids)).order_by(run.id).with_for_update())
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
    ).where(run.task_id == Task.id, array_member(run.id, candidate_ids),
        *_orphan_conditions(run, "run", stale_seconds),
    ).returning(run.id, run.task_id, run.account_id, run.batch_id, run.status, run.data,
                run.execution_id, Task.source_system, run.result_summary, run.error_message, Task.task_type)
    return rows(cur.connection, statement)


def release_orphaned_leases_cur(cur, run_ids: list[int]) -> None:
    if run_ids:
        with operation_session(cur.connection) as session:
            session.execute(delete(Lease).where(array_member(Lease.run_id, run_ids)), execution_options={"synchronize_session": False})
