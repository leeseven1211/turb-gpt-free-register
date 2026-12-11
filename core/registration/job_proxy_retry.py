"""按原注册事实决定是否更换代理重试。"""

from core.registration.job_proxy_signals import (
    _confirmed_registration_proxy_transport_failure,
    _has_registration_safety_fence,
    _is_pre_account_transport_failure,
    _is_transient_registration_proxy_error,
)


def _should_retry_registration_resume_with_new_proxy(
    result: object,
    job: dict,
    retry_attempt: int,
    *,
    existing_password: str,
) -> bool:
    """原身份仅在本轮初始登录 GET 明确失败时有界换线，不重放未知认证 POST。"""
    from core.registration import service

    if (str(job.get("job_type") or "") != "registration_resume"
            or retry_attempt >= service._registration_proxy_retry_limit()
            or not str(existing_password or "").strip()
            or not _confirmed_registration_proxy_transport_failure(result)):
        return False
    original_email = str(job.get("email") or "").strip().casefold()
    return (
        bool(original_email)
        and original_email == str(result.get("email") or "").strip().casefold()
        and result.get("resume_login_get_transport_failure") is True
        and result.get("resume_proxy_rotation_ready") is True
        and isinstance(result.get("resume_proxy_rotation_profile_id"), str)
        and bool(result["resume_proxy_rotation_profile_id"].strip())
        and not result.get("success")
        and not result.get("access_token")
    )


def _should_retry_registration_with_new_proxy(
    result: object,
    proxy_lease: object,
    retry_attempt: int,
) -> bool:
    """决定是否释放当前线路并用新线路重新执行整段浏览器注册。"""
    from core.registration import service

    if retry_attempt >= service._registration_proxy_retry_limit():
        return False
    if not isinstance(result, dict):
        return False
    if (result.get("route_recovery_blocked") is True
            or result.get("cause_code") == "registration_route_close_failed"):
        return False
    if "route_recovery_ready" in result:
        # 已参与保留现场的驱动必须由专门交接分支恢复，不能回退整段重注册。
        return False
    # 已落库的账号、待邮箱验证检查点或 access token 都不能再从头注册。
    # 明确的资料页拒绝也只做分类和人工对账，不自动新建第二个账号。
    if result.get("account_id") is not None or result.get("registration_pending"):
        return False
    if str(result.get("access_token") or "").strip():
        return False
    # 本地尚未拿到 account_id 并不等于远端尚未创建账号；只要身份或
    # checkpoint 已推进，就必须先走恢复/对账，禁止从头注册同一邮箱。
    if _has_registration_safety_fence(result):
        return False
    from core.registration.route_recovery import result_route_failure

    failure = result_route_failure(result)
    if failure is not None:
        # 外层只能重建未发生身份写入的认证；其余动作由驱动保留现场续接。
        return failure.operation == "preauth" and failure.replay_safe
    # Auth authorize 在密码、OTP 和账号持久化之前被当前边缘路由拒绝时，
    # Protocol 会明确标记 retry_as_new_route。此时可释放 1024Proxy 租约后
    # 继续使用同一原邮箱重跑；任何未带该结构化标记的 HTTP 4xx 仍不自动重试。
    if (
        bool(result.get("retry_as_new_route"))
        and str(result.get("error_code") or "") == "auth_route_rejected"
    ):
        return (
            not _has_registration_safety_fence(result)
            and str(result.get("remote_identity") or "").strip().lower() in {"", "unknown"}
            and not result.get("request_unknown")
            and not result.get("manual_reconcile")
        )
    try:
        from core.auth.challenge import safe_to_start_new_registration

        pre_auth_transport_failure = _is_pre_account_transport_failure(result)
        if not safe_to_start_new_registration(result):
            # Before the email/auth page mounts, the remote identity is often
            # still unknown. A pure transport failure at that point has not
            # acknowledged account creation, so it is safe to rotate the
            # disposable registration route. A legacy driver may still carry
            # request_unknown for this pre-account transport failure; the
            # durable account/checkpoint guards above remain authoritative.
            if not pre_auth_transport_failure:
                return False
    except Exception:
        # Keep the existing conservative guards if the compatibility adapter
        # cannot be imported during a legacy test/bootstrap path.
        pass
    return _is_transient_registration_proxy_error(result.get("error"))


def _is_retryable_registration_proxy_acquisition_error(error: object) -> bool:
    """识别代理申请阶段的可恢复错误，避免配置类错误被盲目重试。"""
    text = str(error or "").lower()
    if not text:
        return False
    if _is_transient_registration_proxy_error(error):
        return True
    # 1024Proxy 的底层异常会被 acquire_* 统一包成这两类错误；其中也包含
    # 批次返回重复/隔离端点的情况，下一次请求会使用新的轮换序号。
    return "1024proxy 获取失败" in text or "1024proxy 批量获取失败" in text
