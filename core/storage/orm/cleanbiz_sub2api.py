"""Sub2API 受理与退出的普通集合查询，保留原始锁序和围栏条件。"""
from sqlalchemy import any_, func, or_, select, update

from core.storage.orm.domain_commands import columns, equal
from core.storage.orm.integration_entities import Sub2apiJob as Job, Sub2apiDisconnection as Deleted
from core.storage.orm.cleanbiz_operations import Run, Lease, rows, execute

_TERMINAL = ("cancelled", "stopped", "terminated")


def not_deleted():
    return ~select(Deleted.credential_id).where(Deleted.credential_id == Job.credential_id,
        Deleted.backend == Job.backend, or_(Deleted.remote_account_id == Job.remote_account_id,
            Deleted.remote_account_id == Job.target_key,
            Job.remote_account_id.is_(None) & (Job.target_key == 0))).exists()


def busy(connection, account_id, active, *, excluding_run=None):
    run = select(Run.id).where(equal(Run.account_id, account_id), Run.resource_family == "openai_interactive",
        Run.status == any_(list(active)))
    lease = select(Lease.account_id).where(equal(Lease.account_id, account_id),
        Lease.resource_family == "openai_interactive", Lease.expires_at > func.now())
    if excluding_run is not None:
        run = run.where(Run.id != excluding_run)
        lease = lease.where(Lease.run_id != excluding_run)
    return rows(connection, select(or_(run.exists(), lease.exists()).label("busy")))[0]["busy"]


def cancel(connection, job_id, generation, run_id, execution_id):
    return execute(connection, update(Job).where(equal(Job.id, job_id), equal(Job.generation, generation),
        equal(Job.run_id, run_id), Run.id == Job.run_id, equal(Run.execution_id, execution_id),
        Job.status.not_in(("superseded", "disconnected"))).values(status="cancelled", stage="cancelled",
            dispatch_requested=False, error_code="sub2api_sync_cancelled", error="用户已停止补传，可手动再次排队",
            updated_at=func.now()))


def recover_cancelled(connection, active):
    return execute(connection, update(Job).where(Run.id == Job.run_id,
        Job.status == any_(list((*active, "pending", "blocked_backend"))), Run.status.in_(_TERMINAL))
        .values(status="cancelled", stage="cancelled", dispatch_requested=False,
            error_code="sub2api_sync_cancelled", error="用户已停止补传，可手动再次排队", updated_at=func.now()))


def recover_pending(connection, active):
    current = select(Run.id).where(Run.id == Job.run_id, Run.status == any_(list(active))).exists()
    return execute(connection, update(Job).where(Job.status == any_(list(active)), ~current)
        .values(status="pending", stage="recovered", task_id=None, run_id=None,
            dispatch_requested=True, next_attempt_at=func.now(), updated_at=func.now()))


def due(connection, backend, include_retries, *, exclude_cancelled=False):
    conditions = [equal(Job.backend, backend), Job.status.in_(("pending", "blocked_backend")),
        or_(Job.trigger == "manual", not_deleted()), or_(Job.dispatch_requested, include_retries),
        Job.next_attempt_at <= func.now()]
    if exclude_cancelled:
        conditions.append(~select(Run.id).where(Run.id == Job.run_id, Run.status.in_(_TERMINAL)).exists())
    return rows(connection, select(*columns(Job)).where(*conditions).order_by(Job.next_attempt_at, Job.id)
        .limit(100).with_for_update(of=Job, skip_locked=True))
