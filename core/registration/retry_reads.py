"""为列表和重跑受理成组读取注册身份、账号及 Attempt。"""

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

from core import db
from core.registration.retry_policy import _RETRYABLE_REGISTRATION_JOB_STATUSES, _build_retry_info


logger = logging.getLogger("core.registration_service")

_RETRY_ROOT_PROJECTION: ContextVar[bool] = ContextVar("_RETRY_ROOT_PROJECTION", default=False)


@contextmanager
def _retry_root_projection():
    """在只读列表重试投影期间对根任务启用窄列查询，不读取 data TOAST。"""
    token = _RETRY_ROOT_PROJECTION.set(True)
    try:
        yield
    finally:
        _RETRY_ROOT_PROJECTION.reset(token)


def _retry_jobs_by_ids(job_ids: list[int]) -> dict[int, dict]:
    """批量读取重试来源，避免任务中心每行单独查询。"""
    if not job_ids:
        return {}
    if _RETRY_ROOT_PROJECTION.get():
        from core.storage.registration import jobs_repository

        return jobs_repository.list_retry_root_jobs(job_ids)
    from core.storage import records as record_store

    rows = record_store.list_rows(record_store.JOBS, where='id = ANY(%s)', params=(job_ids,))
    return {int(row["id"]): row for row in rows}


def _retry_roots_for_jobs(jobs: list[dict]) -> dict[int, dict]:
    """子任务续跑必须核对根记录；缺失或读取失败时保持拒绝。"""
    from core.registration import service

    ids = sorted({
        service._root_job_id_for_job(job) for job in jobs
        if service._root_job_id_for_job(job) != int(job.get("id") or 0)
    })
    try:
        with _retry_root_projection():
            return _retry_jobs_by_ids(ids)
    except Exception:
        logger.exception("读取续跑根任务失败，保持身份校验拒绝")
        return {}


def get_retry_info(job: dict, *, account_override: dict | None = None) -> dict:
    """返回给 API/UI 的重试能力描述，不依赖前端猜测错误阶段。"""
    from core.registration import service

    status = str(job.get("status") or "")
    if status not in _RETRYABLE_REGISTRATION_JOB_STATUSES:
        return _build_retry_info(job, account=None, successful_retry=None)
    successful_retry = db.get_successful_retry_for_job(int(job.get("id") or 0))
    account = None if successful_retry is not None else (
        account_override if account_override is not None else service._account_for_job(job)
    )
    attempt, attempt_read_failed = service._read_linked_attempt_for_job(job)
    roots = _retry_roots_for_jobs([job])
    return _build_retry_info(
        job,
        account=account,
        successful_retry=successful_retry,
        attempt=attempt,
        attempt_read_failed=attempt_read_failed,
        root_job=roots.get(service._root_job_id_for_job(job)),
    )


def get_retry_info_bulk(jobs: list[dict]) -> dict[int, dict]:
    """批量生成列表重试信息，查询次数固定，不随当前页行数增长。"""
    from core.registration import service

    rows = [dict(job) for job in (jobs or [])]
    terminal = [
        job for job in rows
        if str(job.get("status") or "") in _RETRYABLE_REGISTRATION_JOB_STATUSES
    ]
    successful_by_job = db.get_successful_retries_for_jobs(terminal)
    needs_accounts = [job for job in terminal if int(job.get("id") or 0) not in successful_by_job]
    roots = _retry_roots_for_jobs(terminal)
    root_ids = sorted({
        root_job_id
        for job in terminal
        if service._attempt_id_for_job(job) is not None
        for root_job_id in [service._root_job_id_for_job(job)]
        if root_job_id > 0
    })
    attempts_by_root = {}
    attempt_read_failed_roots: set[int] = set()
    if root_ids:
        try:
            from core.storage import registration as registration_store

            attempts_by_root = registration_store.get_attempts_for_root_jobs(root_ids)
        except Exception:
            logger.exception("批量读取根注册 Attempt 失败")
            # 任何已建立 Attempt link 的行都必须 fail closed；不能因一次
            # 批量读取异常而重新显示“重新执行注册”。
            attempt_read_failed_roots.update(root_ids)
        else:
            # 查询成功但缺少某个已链接根任务，同样属于事实链损坏。
            attempt_read_failed_roots.update(set(root_ids) - set(attempts_by_root))
    account_lookup_jobs = []
    for job in needs_accounts:
        lookup = job
        if not str(job.get("email") or "").strip():
            root_id = service._root_job_id_for_job(job)
            attempt = attempts_by_root.get(root_id)
            root = roots.get(root_id) or job
            email = service._registration_identity_email(job, root, attempt)
            if email:
                lookup = dict(job, email=email, account_id=job.get("account_id") or attempt.get("account_id"))
        account_lookup_jobs.append(lookup)
    from core.storage.registration.jobs_repository import retry_account_projection

    with retry_account_projection(roots_by_id=roots):
        accounts_by_job = db.get_accounts_for_jobs(account_lookup_jobs, attempts_by_root=attempts_by_root)
    return {
        int(job.get("id") or 0): _build_retry_info(
            job,
            account=accounts_by_job.get(int(job.get("id") or 0)),
            successful_retry=successful_by_job.get(int(job.get("id") or 0)),
            attempt=attempts_by_root.get(service._root_job_id_for_job(job)),
            attempt_read_failed=service._root_job_id_for_job(job) in attempt_read_failed_roots,
            root_job=roots.get(service._root_job_id_for_job(job)),
        )
        for job in rows
    }


@dataclass(frozen=True)
class _RetryFacts:
    source: dict | None
    root: dict | None = None
    source_attempt: dict | None = None
    root_attempt: dict | None = None
    account: dict | None = None
    successful: dict | None = None


def _prefetch_retry_facts(job_ids: list[int]) -> dict[int, _RetryFacts]:
    from core.registration import service
    from core.storage import registration

    jobs = _retry_jobs_by_ids(job_ids)
    terminal = [job for job in jobs.values() if job["status"] in _RETRYABLE_REGISTRATION_JOB_STATUSES]
    roots = dict(jobs)
    missing_root_ids = sorted({service._root_job_id_for_job(job) for job in terminal} - jobs.keys())
    roots.update(_retry_jobs_by_ids(missing_root_ids))
    attempt_ids = sorted({
        attempt_id for job in (*terminal, *roots.values())
        if (attempt_id := service._attempt_id_for_job(job)) is not None
    })
    try:
        attempts = registration.get_attempts_by_ids(attempt_ids)
    except Exception:
        logger.exception("批量读取重跑关联 Attempt 失败")
        attempts = {}
    accounts = db.get_accounts_for_jobs(
        terminal,
        attempts_by_root={
            root_id: attempts[attempt_id] for root_id, root in roots.items()
            if (attempt_id := service._attempt_id_for_job(root)) in attempts
        },
    )
    account_ids = sorted({
        int(row["id"]) for row in accounts.values() if not str(row.get("access_token") or "").strip()
    })
    try:
        account_attempts = registration.get_latest_attempts_by_accounts(account_ids)
    except Exception:
        account_attempts = {}
    successful = db.get_successful_retries_for_jobs(terminal)
    facts = dict.fromkeys(job_ids, _RetryFacts(source=None))
    for job_id, job in jobs.items():
        root = roots.get(service._root_job_id_for_job(job))
        account = accounts.get(job_id)
        facts[job_id] = _RetryFacts(
            source=job, root=root, source_attempt=attempts.get(service._attempt_id_for_job(job)),
            root_attempt=attempts.get(service._attempt_id_for_job(root or job)),
            account=service._with_registration_state(account, account_attempts.get(account["id"])) if account else None,
            successful=successful.get(job_id),
        )
    return facts
