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
    # 等待提示来自较早的派发快照。已获准或取消的执行不能被迟到提示改回阻塞。
    blocked = list(reasons)
    records.patch_rows_where(
        records.JOBS, changes={'concurrency_blocked_by': blocked},
        where=lambda job: (job.id == int(job_id)) & (job.status == "pending")
        & job.data["concurrency_blocked_by"].is_distinct_from(blocked),
    )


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
