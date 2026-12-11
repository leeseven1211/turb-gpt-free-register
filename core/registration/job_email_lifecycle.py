"""按注册结果保护、归还或标记原邮箱。"""

import logging

from core import db

logger = logging.getLogger("core.registration_service")


def _release_unconsumed_job_email(email: str | None, reason: str) -> None:
    """仅供明确未开始注册的管理路径回收尚未消耗的邮箱。"""
    if not email:
        return
    try:
        from core.email.provider import release_email_if_unconsumed

        release_email_if_unconsumed(email, note=f"任务未消耗，已自动回收: {reason[:180]}")
    except Exception:
        logger.exception("[Service] 回收未消耗邮箱失败: %s", email)


def _retain_job_email(email: str | None, reason: str, *, source: str | None = None) -> None:
    """中途失败时保留原邮箱，避免其他任务领取或自动停用。"""
    address = str(email or "").strip()
    if not address:
        return
    try:
        from core.email.provider import retain_email

        selected_source = retain_email(
            address,
            source=source,
            note=f"注册任务中途结束，保留给原任务链重跑: {str(reason or '')[:180]}",
        )
        logger.warning(
            "[Service] 已保留注册邮箱，等待原任务链重跑或人工对账: source=%s email=%s",
            selected_source,
            address,
        )
    except Exception:
        logger.exception("[Service] 保留注册邮箱失败: %s", address)


def _mark_job_email_permanently_unusable(
    email: str | None,
    reason: str,
    *,
    source: str | None,
) -> bool:
    """仅处理 OAuth 的结构化永久失效结果，且必须使用任务已确认的来源。"""
    address = str(email or "").strip()
    if not address:
        return False
    selected_source = str(source or "").strip()
    if not selected_source:
        logger.error("[Service] 缺少任务邮箱来源，拒绝标记邮箱永久失效: %s", address)
        return False
    try:
        from core.email.provider import mark_email_permanently_unusable

        resolved_source = mark_email_permanently_unusable(
            address,
            source=selected_source,
            note=f"上游明确确认账号永久失效: {str(reason or '')[:180]}",
        )
        logger.warning(
            "[Service] 已按上游明确结果标记注册邮箱永久失效: source=%s email=%s",
            resolved_source,
            address,
        )
        return True
    except Exception:
        logger.exception("[Service] 标记注册邮箱永久失效失败: %s", address)
        return False


def _mark_registration_attempt_deactivated(
    account_id: int | None,
    reason: str,
    *,
    error_code: str | None = None,
) -> bool:
    """收口上游已明确永久失效的 Attempt 与已落库账号。"""
    from core.registration import service

    normalized_reason = str(reason or "账号已明确永久失效").strip()[:1000]
    normalized_code = str(error_code or "").strip()[:120]
    try:
        resolved_account_id = int(account_id) if account_id is not None else None
    except (TypeError, ValueError):
        resolved_account_id = None
    changed = False
    attempt_id = getattr(service._THREAD_CTX, "attempt_id", None)
    if attempt_id is not None:
        try:
            from core.storage import registration

            registration.advance_checkpoint(
                int(attempt_id),
                "failed",
                run_id=getattr(service._THREAD_CTX, "run_id", None),
                job_id=getattr(service._THREAD_CTX, "job_id", None),
                execution_id=getattr(service._THREAD_CTX, "execution_id", None),
                event_type="account_deactivated",
                level="WARNING",
                message=normalized_reason,
                detail={"account_unusable_error_code": normalized_code} if normalized_code else {},
                remote_identity_state="confirmed",
                remote_account_state="confirmed",
                local_account_state="persisted" if resolved_account_id is not None else "none",
                target_status="deactivated",
            )
            changed = True
        except Exception:
            logger.exception("[Job %s] 写入账号永久失效 Attempt 失败", getattr(service._THREAD_CTX, "job_id", None))

    if resolved_account_id is not None:
        try:
            changed = db.mark_account_deactivated(
                resolved_account_id,
                normalized_reason,
                source="registration_postprocess",
            ) or changed
        except Exception:
            logger.exception("[Service] 标记已落库账号永久失效失败: account_id=%s", resolved_account_id)
    return changed


def _mark_completed_registration_email(
    email: str | None,
    account_id: int | None,
    *,
    resumed: bool = False,
    source: str | None = None,
) -> bool:
    """注册主体成功后把邮箱收口为已使用，并让邮箱服务登记 OpenAI。"""
    if not email:
        return False
    try:
        from core.email.provider import release_email

        note_prefix = "继续注册已完成" if resumed else "注册已完成"
        release_kwargs = {"source": source} if source else {}
        resolved_source = release_email(
            email,
            status="used",
            note=f"{note_prefix}，已绑定账号 #{account_id or '-'}",
            **release_kwargs,
        )
        logger.info(
            "[Service] 已收口注册账号邮箱: source=%s account_id=%s resumed=%s",
            resolved_source,
            account_id,
            resumed,
        )
        return True
    except Exception:
        logger.exception("[Service] 收口注册账号邮箱失败: account_id=%s resumed=%s", account_id, resumed)
        return False


def _mark_completed_resume_email(
    email: str | None,
    account_id: int | None,
    *,
    source: str | None = None,
) -> bool:
    """恢复任务成功后把曾被失败分支标记的邮箱重新收口为已使用。"""
    from core.registration import service

    return service._mark_completed_registration_email(email, account_id, resumed=True, source=source)
