"""派生地址与原任务/注册事实的同事务绑定。"""
from sqlalchemy import bindparam, func, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage import postgres as postgres_store, records as record_store
from core.storage.orm.operation_entities import OperationTask
from core.storage.orm.registration_entities import RegistrationFact
from core.storage.orm.session import orm_session


def _bind_business(allocation: dict, *, job_id=None, attempt_id=None, root_task_id=None, conn):
    """外部传入连接时，地址与原 job、Attempt 的绑定同提交同回滚。"""
    from core.storage.email import address_allocations as legacy

    changes = {"email": allocation["address"], "email_source": allocation["source"],
               "email_address_id": allocation["id"], "email_lease_id": f"allocation:{allocation['id']}"}
    job = record_store.get_row(record_store.JOBS, int(job_id), conn=conn, for_update=True) if job_id else None
    if job_id:
        if not job:
            raise ValueError("注册任务不存在")
        record_store.patch_row(record_store.JOBS, int(job_id), changes, conn=conn)
        attempt_id = attempt_id or job.get("attempt_id")
    with conn.cursor() as cur:
        attempts = postgres_store.qualified("registration_attempts")
        cur.execute("SELECT to_regclass(%s) AS relation", (attempts,))
        if cur.fetchone()["relation"]:
            where = "id = %s" if attempt_id else "root_job_id = %s"
            lookup = attempt_id or (job.get("root_job_id") or job_id if job else None)
            if lookup:
                model = RegistrationFact
                predicate = model.id == int(lookup) if attempt_id else model.root_job_id == int(lookup)
                statement = update(model).where(predicate).values(email=allocation['address'], email_snapshot=allocation['address'],
                    email_source=allocation['source'], data=model.data.op('||')(bindparam('allocation_changes', changes, type_=JSONB)),
                    updated_at=func.now()).execution_options(synchronize_session=False)
                with orm_session(conn) as session:
                    changed = session.execute(statement).rowcount
                if attempt_id and changed != 1:
                    raise ValueError("注册 Attempt 不存在")
        if root_task_id:
            tasks = postgres_store.qualified("operation_tasks")
            cur.execute("SELECT to_regclass(%s) AS relation", (tasks,))
            if cur.fetchone()["relation"]:
                statement = update(OperationTask).where(OperationTask.id == int(root_task_id)).values(
                    data=OperationTask.data.op('||')(bindparam('allocation_changes', changes, type_=JSONB)),
                    updated_at=func.now()).execution_options(synchronize_session=False)
                with orm_session(conn) as session:
                    session.execute(statement)
    batch_id = str(job.get("batch_id") or "").strip() if job else ""
    if batch_id:
        claim_key = f"{batch_id}\x1f{allocation['address_norm']}"
        record_store.upsert_row_by(record_store.REGISTRATION_BATCH_EMAIL_CLAIMS, "claim_key", {
            "claim_key": claim_key, "batch_id": batch_id, "email": allocation["address"], "job_id": int(job_id),
            "email_source": allocation["source"], "claimed_at": legacy._now(),
        }, conn=conn)
