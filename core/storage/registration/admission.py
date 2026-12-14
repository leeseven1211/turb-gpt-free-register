"""注册准入状态的有限存储命令。"""
from core.storage import records


def initialize():
    records.init()


def record_blocked_reasons(job_id, reasons):
    records.patch_row(records.JOBS, int(job_id), {'concurrency_blocked_by': list(reasons)})


def rollback_unstarted_job(job_id, execution_id):
    return records.claim_row(records.JOBS, int(job_id),
        changes={'status': 'pending', 'execution_id': None, 'started_at': None},
        guard='"status" = %s AND "execution_id" = %s', guard_params=('running', str(execution_id)))
