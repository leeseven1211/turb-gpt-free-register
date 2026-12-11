"""判断同一注册 Attempt 可执行的重跑动作。"""

from core import db
from core.registration.retry_postprocess import project_followup_retry


_DEACTIVATED_ATTEMPT_RETRY_REASON = "注册 Attempt 已被上游明确确认永久失效，禁止重跑"
_ATTEMPT_READ_FAILED_RETRY_REASON = "注册 Attempt 读取失败，请稍后重试"
_RETRYABLE_REGISTRATION_JOB_STATUSES = (
    "success",
    "failed",
    "partial_success",
    "stopped",
    "cancelled",
    "interrupted",
    "request_unknown",
    "manual_reconcile",
)


def _build_retry_info(
    job: dict,
    *,
    account: dict | None,
    successful_retry: dict | None,
    attempt: dict | None = None,
    attempt_read_failed: bool = False,
    root_job: dict | None = None,
) -> dict:
    """纯函数版本的任务重试投影；列表页可批量准备关联数据后复用。"""
    from core.registration import service

    status = str(job.get("status") or "")
    info = {
        "retryable": False,
        "retry_action": None,
        "retry_label": None,
        "retry_reason": None,
        "display_status": status,
        "next_actions": [],
    }
    if status not in _RETRYABLE_REGISTRATION_JOB_STATUSES:
        return info

    if attempt_read_failed:
        info.update({
            "display_status": "failed",
            "retry_reason": _ATTEMPT_READ_FAILED_RETRY_REASON,
        })
        return info

    if service._attempt_is_deactivated(attempt):
        info.update({
            "display_status": "failed",
            "retry_reason": _DEACTIVATED_ATTEMPT_RETRY_REASON,
        })
        return info

    attempt_target = str((attempt or {}).get("target_status") or "").strip().lower()
    root_id = service._root_job_id_for_job(job)
    resume_root = job if root_id == int(job.get("id") or 0) else root_job
    error = str(job.get("error_message") or job.get("error") or "")
    if "remail_order_request_unknown" in error or ("Remail" in error and "订单结果待核验" in error):
        info["retry_reason"] = "邮箱订单结果待核验，不能重复下单；需先恢复原订单邮箱"
        return info
    if "registration_identity_verification_required" in error:
        info["display_status"] = "failed"
        info["retry_reason"] = "OpenAI 要求继续身份验证，自动重试无法通过；需人工处理或标记邮箱不可用"
        return info
    remote_account_exists = account is None and any(
        marker in error for marker in ("invalid_auth_step", "落地判定为已有账号")
    )
    if remote_account_exists:
        info["display_status"] = "failed"
        info["retry_reason"] = "远端已存在该邮箱账号且本地没有密码，不能重新执行注册；需人工处理或标记邮箱不可用"
        return info
    pre_account_retryable = account is None and service._pre_account_retry_facts_match(
        job, resume_root, attempt,
    )
    private_resume = account is None and service._pre_account_resume_facts_match(job, resume_root, attempt)
    if status in {"request_unknown", "manual_reconcile"} or attempt_target in {"request_unknown", "manual_reconcile"}:
        info["display_status"] = "failed"
        can_resume = private_resume or bool(
            account
            and resume_root
            and service._roxy_resume_facts_match(job, resume_root, account, attempt, root_id=root_id)
        )
        can_retry = pre_account_retryable
        confirmed_core = bool(
            account and str(account.get("access_token") or "").strip()
            and attempt and attempt.get("remote_account_state") == "confirmed"
            and attempt.get("local_account_state") in {"persisted", "saved"}
            and service._registration_identity_facts_match(job, resume_root, account, attempt, root_id=root_id)
        )
        if not can_resume and not can_retry and not confirmed_core:
            info["retry_reason"] = "缺少可核验的原邮箱或账号恢复资料，无法重跑原任务"
            return info
        if can_retry:
            info["retry_reason"] = "注册尚未进入账号创建阶段，复用原邮箱重跑"

    account_status = str((account or {}).get("account_status") or "").strip().lower()
    codex_status = str((account or {}).get("codex_status") or "").strip().lower()
    if account_status == "deactivated" or codex_status == "deactivated":
        info.update({
            "display_status": "failed",
            "retry_reason": "账号已被上游明确确认永久失效，禁止补跑注册后处理",
        })
        return info

    if successful_retry is not None:
        info["retry_reason"] = f"后续重试任务 #{successful_retry.get('id')} 已成功"
        info["successful_retry_job_id"] = successful_retry.get("id")
        return info

    if private_resume:
        info.update({
            "display_status": "failed",
            "retryable": True,
            "retry_action": "registration_resume",
            "retry_label": "继续注册",
            "retry_reason": "复用原邮箱和已保存密码，自动继续同一注册 Attempt",
            "next_actions": [{"action": "registration_resume", "retryable": True,
                              "reason": "使用原密码自动继续认证"}],
        })
        return info

    if account is None and not pre_account_retryable:
        info["display_status"] = "failed"
        info["retry_reason"] = service._pre_account_submission_retry_reason(attempt)
        return info

    if status == "success" and account is None:
        return info
    if account and db.account_is_deactivated(account):
        info.update({
            "display_status": "deactivated",
            "retry_reason": "账号已废号，不能补跑 Codex",
            "next_actions": [],
        })
        return info
    pending_password = service._pending_registration_password(account)
    pending_checkpoint = str(
        service._account_extra(account).get("registration_checkpoint")
        or (account or {}).get("registration_checkpoint")
        or (account or {}).get("registration_target_status") or ""
    ).strip().lower()
    if (account and not str(account.get("access_token") or "").strip()
            and pending_checkpoint == "email_verification_pending" and not pending_password):
        info["retry_reason"] = "待验证账号缺少已保存密码，不能续跑"
        return info
    if account and pending_password:
        if not resume_root or not service._roxy_resume_facts_match(
            job, resume_root, account, attempt, root_id=root_id,
        ):
            info["retry_reason"] = "待验证账号与原注册 Attempt 未核验，不能续跑"
            return info
        info.update({
            "display_status": "failed",
            "retryable": True,
            "retry_action": "registration_resume",
            "retry_label": "继续注册（协议内核）" if service._resume_driver_unsupported(job) else "继续邮箱验证",
            "retry_reason": (
                "复用已保存密码，由协议内核继续邮箱验证（Rust 内核无续跑入口）"
                if service._resume_driver_unsupported(job)
                else "注册尚未完成；复用原邮箱和已保存密码继续同一账号验证"
            ),
            "next_actions": [{
                "action": "registration_resume",
                "reason": "同一 Attempt 继续完成邮箱验证",
                "retryable": True,
            }],
        })
        return info

    return project_followup_retry(job, account, info, codex_status=codex_status)
