"""核对原注册根任务、Attempt、邮箱和账号身份。"""

import logging

logger = logging.getLogger("core.registration_service")


def _attempt_is_deactivated(attempt: dict | None) -> bool:
    return str((attempt or {}).get("target_status") or "").strip().lower() == "deactivated"


def _attempt_id_for_job(job: dict) -> int | None:
    """仅为已建立事实链接的任务读取 Attempt；旧轻量任务不触发存储初始化。"""
    try:
        attempt_id = int(job.get("attempt_id"))
    except (TypeError, ValueError):
        return None
    return attempt_id if attempt_id > 0 else None


def _root_job_id_for_job(job: dict) -> int:
    try:
        root_job_id = int(job.get("root_job_id") or job.get("id") or 0)
    except (TypeError, ValueError):
        return 0
    return root_job_id if root_job_id > 0 else 0


def _registration_acquisition_id_for_root(root_job_id: int | str) -> str:
    """同一注册根任务在首次领取、子 Run 和人工重跑间共用的领取 ID。"""
    try:
        value = int(root_job_id)
    except (TypeError, ValueError):
        value = 0
    if value <= 0:
        raise ValueError("注册根任务缺少有效 ID，不能创建 Remail 领取意图")
    return f"registration:{value}"


def _read_linked_attempt_for_job(job: dict) -> tuple[dict | None, bool]:
    """读取任务关联的 Attempt，并明确区分未关联与读取失败。"""
    attempt_id = _attempt_id_for_job(job)
    if attempt_id is None:
        return None, False
    try:
        from core.storage import registration as registration_store

        attempt = registration_store.get_attempt(attempt_id)
        # 已建立 durable link 却找不到 Attempt，说明事实链不完整；不能把
        # “查不到”当成“没有永久失效”，否则会放行一条无法核验邮箱状态的重跑。
        return attempt, attempt is None
    except Exception:
        logger.exception("[Job %s] 读取根注册 Attempt 失败", job.get("id"))
        return None, True


def _registration_identity_email(source: dict, root: dict, attempt: dict | None) -> str:
    """从同一根链核验邮箱；空根记录只复用 Attempt 已领取的身份。"""
    if not attempt:
        return ""
    root_id = _root_job_id_for_job(source)
    attempt_id = _attempt_id_for_job(source)
    if (not root_id or str(root.get("id")) != str(root_id) or not attempt_id
            or _attempt_id_for_job(root) != attempt_id or str(attempt.get("id")) != str(attempt_id)):
        return ""
    links = [attempt[key] for key in ("root_job_id", "source_root_job_id") if attempt.get(key) is not None]
    if not links or any(str(value) != str(root_id) for value in links):
        return ""
    root_email = str(root.get("email") or "").strip().casefold()
    snapshot = str(attempt.get("email_snapshot") or "").strip().casefold()
    source_email = str(source.get("email") or "").strip().casefold()
    expected = root_email or snapshot
    if not expected or snapshot != expected:
        return ""
    if not root_email:
        selected = str(root.get("email_source") or "").strip()
        if (not selected or str(source.get("email_source") or "").strip() != selected
                or (attempt.get("email_source") and str(attempt["email_source"]).strip() != selected)):
            return ""
        # 根任务领邮箱前即失败时没有地址；子任务仍必须保存同一领取结果。
        if not source_email and str(source.get("id")) == str(root_id):
            source_email = expected
    legacy = str(attempt.get("email") or "").strip().casefold()
    return expected if source_email == expected and (not legacy or legacy == expected) else ""


def _registration_identity_facts_match(
    source: dict,
    root_job: dict,
    account: dict | None,
    attempt: dict | None,
    *,
    root_id: int,
) -> bool:
    """核验任务根链、原邮箱、账号和 Attempt 是否属于同一身份。"""
    if not account or not attempt:
        return False
    if not root_job:
        return False
    try:
        if int(root_job.get("id") or 0) != root_id:
            return False
        account_id = int(account.get("id"))
        attempt_id = int(attempt.get("id"))
        source_attempt_id = int(source.get("attempt_id"))
        root_attempt_id = int(root_job.get("attempt_id"))
    except (TypeError, ValueError):
        return False
    if account_id <= 0 or attempt_id <= 0 or source_attempt_id != attempt_id or root_attempt_id != attempt_id:
        return False
    for item in (source, root_job, attempt):
        linked_account_id = item.get("account_id")
        if linked_account_id is not None:
            try:
                if int(linked_account_id) != account_id:
                    return False
            except (TypeError, ValueError):
                return False
    for field in ("root_job_id", "source_root_job_id"):
        linked_root_id = attempt.get(field)
        if linked_root_id is not None:
            try:
                if int(linked_root_id) != root_id:
                    return False
            except (TypeError, ValueError):
                return False
    if attempt.get("root_job_id") is None and attempt.get("source_root_job_id") is None:
        return False
    expected_email = _registration_identity_email(source, root_job, attempt)
    if not expected_email:
        return False
    for address in (
        account.get("email"),
        attempt.get("email_snapshot"),
    ):
        if str(address or "").strip().casefold() != expected_email:
            return False
    legacy_attempt_email = str(attempt.get("email") or "").strip()
    if legacy_attempt_email and legacy_attempt_email.casefold() != expected_email:
        return False
    return True


def _pre_account_identity_facts_match(
    job: dict, root: dict | None, attempt: dict | None, *, allow_unclaimed_email: bool = False,
) -> bool:
    """无账号记录时，自动确认原任务链和 Attempt 使用同一邮箱。"""
    if not root or not attempt:
        return False
    root_id = _root_job_id_for_job(job)
    if str(root.get("id")) != str(root_id):
        return False
    if any(item.get("account_id") is not None for item in (job, root, attempt)):
        return False
    if not _attempt_id_for_job(job) or _attempt_id_for_job(job) != _attempt_id_for_job(root):
        return False
    if str(attempt.get("id")) != str(_attempt_id_for_job(job)):
        return False
    if str(attempt.get("root_job_id") or attempt.get("source_root_job_id")) != str(root_id):
        return False
    if any(attempt.get(key) is not None and str(attempt[key]) != str(root_id)
           for key in ("root_job_id", "source_root_job_id")):
        return False
    email = _registration_identity_email(job, root, attempt)
    if (not str(root.get("email") or "").strip() and not str(attempt.get("email_snapshot") or "").strip()
            and allow_unclaimed_email):
        # 邮箱尚未领取、注册尚未开始时没有原邮箱可复用；仍核对同一来源及 Attempt，
        # 让新 Run 继续领取。已有邮箱、密码或任何远端提交事实都不能进入此分支。
        source = str(root.get("email_source") or "").strip()
        return bool(
            source and str(job.get("email_source") or "").strip() == source
            and (not attempt.get("email_source") or str(attempt["email_source"]).strip() == source)
            and not any(str(value or "").strip() for value in (
                job.get("email"), attempt.get("email_snapshot"), attempt.get("email"),
            ))
            and attempt.get("checkpoint") == "created"
            and attempt.get("remote_identity_state") == "not_started"
            and attempt.get("remote_account_state") == "not_started"
            and attempt.get("local_account_state") in {"none", "not_started"}
            and (attempt.get("data") or {}).get("has_password") is not True
        )
    return bool(email)
