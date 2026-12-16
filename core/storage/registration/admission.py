"""注册准入状态的有限存储命令。"""
from core.storage import records, registration
from core.storage.registration.job_source_writes import queue_job


def initialize():
    records.init()
    registration.init()


def sync_job_projection(job_id):
    """保留旧投影桥的动态替换、兼容 schema 初始化和异常隔离。"""
    from core.storage import db_legacy

    return db_legacy._sync_operation_job(int(job_id))


def record_blocked_reasons(job_id, reasons):
    records.patch_row(records.JOBS, int(job_id), {'concurrency_blocked_by': list(reasons)})


def rollback_unstarted_job(job_id, execution_id):
    registration.init()
    with records.transaction() as conn:
        changed = records.claim_row(
            records.JOBS, int(job_id),
            changes={"status": "pending", "execution_id": None, "started_at": None},
            guard='"status" = %s AND "execution_id" = %s', guard_params=("running", str(execution_id)),
            conn=conn,
        )
        if changed:
            queue_job(conn, job_id)
        return changed
