"""Sub2API 补传任务的执行归属、代际续接和终态写入。"""

from __future__ import annotations

from datetime import timedelta
from sqlalchemy import any_, bindparam, func, or_, select, update
from core.storage.orm.domain_commands import columns, equal, execute, one
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.integration_entities import Sub2apiJob as Job, Sub2apiDisconnection as Deleted


from psycopg.errors import LockNotAvailable, UniqueViolation
from psycopg.rows import dict_row

from core.storage import postgres, sub2api_associations as associations
from core.storage.sub2api_job_model import ACTIVE, _public, _table, credential_generation
from core.storage.sub2api_repair_ownership import credential_scope as binding_scope
from core.storage.sub2api_repair_ownership import job_binding_matches, locked_credentials
from core.storage.sub2api_schema import init


def begin(job_id, *, generation, run_id):
    init()
    with postgres.connect(row_factory=dict_row) as conn:
        deleted = select(Deleted.credential_id).where(Deleted.credential_id == Job.credential_id,
            Deleted.backend == Job.backend, or_(Deleted.remote_account_id == Job.remote_account_id,
                Deleted.remote_account_id == Job.target_key,
                Job.remote_account_id.is_(None) & (Job.target_key == 0))).exists()
        return _public(one(conn, update(Job).where(equal(Job.id, job_id), equal(Job.generation, generation),
            equal(Job.run_id, run_id), Job.status == any_(list(ACTIVE)), or_(Job.trigger == "manual", ~deleted)).values(
                status="running", stage="upload", attempt_count=Job.attempt_count + 1, updated_at=func.now()).returning(*columns(Job))))


def rename_reference(job_id, *, filename, generation, run_id):
    init()
    with postgres.connect() as conn:
        execute(conn, update(Job).where(equal(Job.id, job_id), equal(Job.generation, generation), equal(Job.run_id, run_id))
                .values(filename=filename, updated_at=func.now()))


def requeue_generation(job, observed_credential):
    """只接续原 Run 的目标，在账本事务内重新核验已读取的稳定凭证行。"""
    credential_id = int(observed_credential["id"])
    if job.get("credential_id") not in (None, credential_id):
        return False
    observed_scope = binding_scope(observed_credential)
    if not observed_scope:
        return False
    observed = {"email": job["email"], "credential_scope": observed_scope,
                "generation": credential_generation(observed_credential["content"])}
    table = _table()
    try:
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            if not associations._queue_lock(cur, credential_id, job["backend"]):
                return False
            credential = locked_credentials(cur, [credential_id]).get(credential_id)
            if (not credential or credential.get("archived") or not job_binding_matches(observed, credential)
                    or ((job.get("credential_scope") is not None or associations.job_target(job)
                         or not job.get("credential_id")) and not job_binding_matches(job, credential))):
                return False
            generation = credential_generation(credential["content"])
            if generation == job["generation"]:
                return False
            cur.execute(f"""WITH original AS (
                SELECT id FROM {table} WHERE id=%s FOR UPDATE NOWAIT
            )
                UPDATE {table} j SET filename=%s,credential_id=%s,generation=%s,
                status='pending',stage='pending',error_code=NULL,error=NULL,trigger='generation_changed',
                dispatch_requested=TRUE,attempt_count=0,task_id=NULL,run_id=NULL,next_attempt_at=now(),updated_at=now()
                FROM original
                WHERE j.id=original.id AND j.generation=%s AND j.run_id=%s AND j.status='running'
                  AND j.credential_id IS NOT DISTINCT FROM %s AND j.remote_account_id IS NOT DISTINCT FROM %s
                  AND NOT {associations.deleted_job_sql("j")}
                  AND NOT EXISTS (SELECT 1 FROM {table} other WHERE other.id<>j.id
                    AND other.backend=j.backend AND other.target_key=j.target_key
                    AND (other.filename=%s OR other.credential_id=%s))""",
                        (job["id"], credential["filename"], credential_id, generation, job["generation"],
                         job["run_id"], job.get("credential_id"), job["remote_account_id"],
                         credential["filename"], credential_id))
            return cur.rowcount == 1
    except (LockNotAvailable, UniqueViolation):
        # 其他执行仍持有或已占用目标账本位置，保留原记录等下次收口。
        return False


def cancel(job_id, *, generation, run_id, execution_id):
    """取消只收口匹配的执行，不写凭证元数据，也不替代账号租约。"""
    from core.storage.operations import store as operation

    init()
    with postgres.connect() as conn, conn.cursor() as cur:
        from core.storage.orm.cleanbiz_sub2api import cancel as cancel_job
        return cancel_job(conn, job_id, generation, run_id, execution_id) == 1


def _lock_finish_rows(conn, key, metadata):
    """执行围栏后按凭证、Job 的顺序加锁，锁内再核对归属与代际。"""
    from core.storage.sub2api_work import credential_reference

    credential = None
    if metadata is not None:
        ref = one(conn, select(Job.credential_id, Job.filename, Job.backend).where(*key))
        if not ref or ref["filename"] != metadata["filename"]:
            return None, None
        credential = credential_reference(ref["filename"], ref["credential_id"], conn=conn, for_update=True)
        if not credential or credential.get("archived") or credential["filename"] != ref["filename"]:
            return None, None
        key = (*key, Job.backend == ref["backend"], Job.filename == ref["filename"],
               Job.credential_id == ref["credential_id"])
    row = one(conn, select(*columns(Job)).where(*key).with_for_update())
    if row and credential and (
        not job_binding_matches(row, credential) or credential_generation(credential["content"]) != row["generation"]
    ):
        return None, None
    return row, credential


def finish(
    job_id,
    *,
    generation,
    run_id,
    status,
    stage,
    error_code=None,
    error=None,
    remote_account_id=None,
    delay_seconds=0,
    write_metadata=None,
    metadata=None,
    fence=None,
    credential_scope=None,
):
    """旧代际/旧 Run 不可回写；元数据在持有该目标行锁期间一起确认。"""
    init()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        if fence is not None:
            from core.storage.operations import store as operation

            operation.fence_execution(cur, run_id, execution_id=fence["execution_id"], lease_token=fence["lease_token"])
        key = (equal(Job.id, job_id), equal(Job.generation, generation), equal(Job.run_id, run_id))
        row, credential = _lock_finish_rows(conn, key, metadata)
        if not row or row["status"] in {"cancelled", "superseded", "disconnected"}:
            return False
        target = associations.job_target(row)
        if remote_account_id is not None and target is not None and remote_account_id != target:
            return False
        deleted = associations.deleted_targets(cur, row["credential_id"], row["backend"])
        if associations.job_is_deleted(row, deleted) or remote_account_id in deleted:
            associations.mark_jobs_disconnected(cur, [job_id])
            return False
        if row["status"] == "success":
            # 显式重跑会先重新绑定 Run，同一轮的重复确认不再改写计数或时间。
            return status == "success" and remote_account_id == target
        if metadata is not None:
            from core.storage.codex.repository import _apply_sub2_job_receipt

            if row["status"] not in ACTIVE:
                return False
            if not _apply_sub2_job_receipt(
                conn, credential, metadata, remote_account_id=remote_account_id, backend=row["backend"],
            ):
                return False
        if write_metadata is not None:
            write_metadata()
        scope = credential_scope if status == "success" and credential_scope else None
        execute(conn, update(Job).where(equal(Job.id, job_id)).values(status=status, stage=stage,
            error_code=error_code, error=error, dispatch_requested=status == "blocked_backend",
            credential_scope=func.coalesce(bindparam("credential_scope", scope, type_=Job.credential_scope.type), Job.credential_scope),
            remote_account_id=func.coalesce(bindparam("remote_id", remote_account_id, type_=Job.remote_account_id.type), Job.remote_account_id),
            next_attempt_at=func.now() + timedelta(seconds=max(0, delay_seconds)), updated_at=func.now()))
        return True
