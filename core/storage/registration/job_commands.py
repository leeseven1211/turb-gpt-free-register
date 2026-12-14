"""注册作业派发、配置关联与自动重试统计的有限写入意图。"""
from __future__ import annotations


def _patch(repository, job_id, changes):
    # 继续通过调用方原仓储执行，保留旧 db 和测试动态替换的回调轨迹。
    return repository._patch_job(job_id, changes)


def mark_dispatch_ready(job_id: int, *, account_task_id: int | None, repository) -> bool:
    return _patch(repository, int(job_id), {
        "registration_dispatch_ready": True,
        "registration_account_task_id": account_task_id,
    })


def link_account_setup_task(job_id: int, *, task_id: int, repository) -> bool:
    return _patch(repository, int(job_id), {"registration_account_task_id": int(task_id)})


def record_auto_retry_failure(job_id: int, *, count: int, error: str, repository) -> bool:
    return _patch(repository, job_id, {
        "auto_retry_count": count,
        "auto_retry_last_error": error[:300],
    })


def record_auto_retry_result(
    job_id: int, *, count: int, retried_at: str, outcome: str, disabled: bool, repository,
) -> bool:
    changes = {"auto_retry_count": count, "auto_retry_at": retried_at,
               "auto_retry_last_result": outcome}
    if disabled:
        changes["auto_retry_disabled"] = True
    return _patch(repository, job_id, changes)
