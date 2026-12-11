"""核对无账号时的重跑身份并读取原续跑证据。"""

from core import db
from core.registration.account_field_facts import (
    _account_extra,
    _pending_registration_password,
)
from core.registration.attempt_identity import (
    _pre_account_identity_facts_match,
    _registration_identity_facts_match,
    _root_job_id_for_job,
)


def _roxy_resume_facts_match(
    source: dict, root_job: dict, account: dict | None, attempt: dict | None, *, root_id: int,
) -> bool:
    """恢复资料完整时继续同一身份，不以历史失败标记阻断续跑。"""
    if not _registration_identity_facts_match(source, root_job, account, attempt, root_id=root_id):
        return False
    extra = _account_extra(account)
    registration_checkpoint = str(
        extra.get("registration_checkpoint")
        or account.get("registration_checkpoint")
        or ""
    ).strip().lower()
    if registration_checkpoint != "email_verification_pending":
        return False
    if not _pending_registration_password(account):
        return False
    attempt_checkpoint = str(attempt.get("checkpoint") or "").strip().lower()
    if attempt_checkpoint in {
        "core_persisted", "completed",
    }:
        return False
    if attempt_checkpoint not in {
        "password_request_started", "password_confirmed", "otp_started", "otp_confirmed",
        "account_request_started", "account_confirmed", "token_obtained", "postprocessing",
        "manual_reconcile", "failed",
    }:
        return False
    attempt_target = str(attempt.get("target_status") or "").strip().lower()
    if attempt_target in {
        "completed", "deactivated",
    }:
        return False
    return True


def _pre_account_resume_facts_match(job: dict, root: dict | None, attempt: dict | None) -> bool:
    """原密码已保存时直接续跑；旧提交未知不要求人工核对。"""
    if not _pre_account_identity_facts_match(job, root, attempt):
        return False
    return (
        (attempt.get("data") or {}).get("has_password") is True
        and attempt.get("checkpoint") in {
            "password_request_started", "password_confirmed", "otp_started", "otp_confirmed",
            "account_request_started", "account_confirmed", "token_obtained", "postprocessing",
            "manual_reconcile", "failed",
        }
        and attempt.get("local_account_state") in {"none", "not_started"}
        and attempt.get("remote_account_state") != "confirmed"
        and attempt.get("target_status") not in {"completed", "deactivated"}
    )


def _private_registration_resume_password(job: dict) -> str:
    """执行时读取原 Attempt 私有密码，不创建待验证账号或替换凭据。"""
    from core.registration import service

    from core.storage import registration

    root_id = _root_job_id_for_job(job)
    root = job if root_id == int(job.get("id") or 0) else db.get_job(root_id)
    attempt, read_failed = service._read_linked_attempt_for_job(job)
    if read_failed or not _pre_account_resume_facts_match(job, root, attempt):
        raise RuntimeError("原任务邮箱或密码恢复资料不完整，无法继续原注册任务")
    private = registration.get_private_resume_context(int(attempt["id"]), email=str(job["email"]).strip())
    password = private.get("password")
    if not isinstance(password, str) or not password.strip():
        raise RuntimeError("原注册 Attempt 缺少已保存密码，无法继续原任务")
    return password


def _pre_account_retry_facts_match(job: dict, root: dict | None, attempt: dict | None) -> bool:
    """未落库任务按原邮箱和 Attempt 身份重跑，远端未知状态不关闭入口。"""
    if not _pre_account_identity_facts_match(job, root, attempt, allow_unclaimed_email=True):
        return False
    # 新 Run 复用原邮箱和 Attempt；旧回执、远端状态与历史检查点不作为重跑门槛。
    return (
        attempt.get("local_account_state") not in {"persisted", "saved"}
        and attempt.get("target_status") not in {"deactivated", "completed"}
    )


def _pre_account_submission_retry_reason(attempt: dict | None) -> str:
    """解释为什么账号尚未落库的注册任务不能重新派发。"""
    if not attempt or attempt.get("id") is None:
        return "缺少可核验的原邮箱或注册 Attempt，无法重跑原任务"
    return "缺少可核验的原邮箱或注册 Attempt，无法重跑原任务"


def _resume_driver_unsupported(job: dict) -> bool:
    """Rust 内核不接受已保存密码续跑；不能把入口指向必然失败的动作。"""
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = job.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else {}
    driver = str((snapshot or {}).get("registration_driver") or "").strip().lower()
    return driver == "sentinel_rs"


def _attempt_has_saved_password(attempt: dict | None) -> bool:
    """只读取原 Attempt 是否存有密码，不返回或记录密码本身。"""
    attempt = attempt or {}
    attempt_id = attempt.get("id")
    email = str(attempt.get("email") or attempt.get("email_snapshot") or "").strip()
    if not attempt_id or not email:
        return False
    try:
        from core.storage import registration

        context = registration.get_private_resume_context(int(attempt_id), email=email) or {}
    except Exception:
        return False
    return bool(str(context.get("password") or "").strip())
