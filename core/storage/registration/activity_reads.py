"""账号补全使用的注册活动读取；保持历史任务类型与默认顺序。"""
from __future__ import annotations


def find_active_registration(account_id: int, email: str) -> dict | None:
    from core.storage import records as record_store

    statuses = (
        "pending", "queued", "running", "stopping", "cancelling", "settling",
        "waiting", "debug_paused",
    )
    jobs = record_store.list_rows(
        record_store.JOBS,
        where=(
            "COALESCE(NULLIF(job_type, ''), 'registration') IN ('registration', 'registration_resume') "
            "AND status = ANY(%s) "
            "AND (account_id = %s OR (%s <> '' AND LOWER(BTRIM(email)) = %s))"
        ),
        params=(list(statuses), int(account_id), str(email or "").strip().lower(), str(email or "").strip().lower()),
        limit=1,
    )
    if not jobs:
        return None
    job = jobs[0]
    return {"id": job["id"], "status": job.get("status"), "job_type": job.get("job_type") or "registration"}

