"""按职责分离的邮箱业务能力；通过原入口保持历史替换点。"""
from __future__ import annotations



def wait_for_otp(
    email: str,
    after_ts: float,
    max_wait: int | None = None,
    poll_interval: int | None = None,
    settle_seconds: int | None = None,
    *,
    email_source: str | None = None,
    force_service: bool | None = None,
    budget=None,
    page_checkpoint=None,
    page_request_timeout: float = 2.0,
) -> str:
    """等待并返回该邮箱最新的 ChatGPT OTP（6 位数字字符串）。

    USE_EMAIL_SERVICE=False 时走手动验证码通道（WebUI 提交 / CLI 输入），
    不再强制要求 Outlook clientId/refreshToken。
    page_request_timeout 仅控制显式页面协作检查的请求上限，不扩大供应商原超时或 budget。
    """
    import core.email.provider as legacy
    if page_checkpoint is not None:
        from core.email.mailbox_wait import use_cooperative_wait
        with use_cooperative_wait(page_checkpoint, request_timeout=page_request_timeout):
            return legacy.wait_for_otp(
                email, after_ts=after_ts, max_wait=max_wait, poll_interval=poll_interval,
                settle_seconds=settle_seconds, email_source=email_source,
                force_service=force_service, budget=budget,
            )
    if budget is not None:
        import math
        from core.email.mailbox_wait import use_budget
        with use_budget(budget):
            remaining = budget.require("邮箱验证码")
            # 旧 provider 会把 max_wait 转成整数；向上取整避免不足一秒时被
            # 提前判超时，实际网络和轮询仍由精确的共享预算裁剪。
            wait_seconds = math.ceil(min(remaining, max_wait) if max_wait is not None else remaining)
            otp = legacy.wait_for_otp(
                email, after_ts=after_ts,
                max_wait=wait_seconds,
                poll_interval=poll_interval, settle_seconds=settle_seconds,
                email_source=email_source, force_service=force_service,
            )
            budget.require("邮箱验证码")
            return otp
    try:
        from config import email as _email_cfg
        use_service = bool(
            getattr(_email_cfg, "USE_EMAIL_SERVICE", True)
            if force_service is None else force_service
        )
    except Exception:
        use_service = True

    if not use_service:
        from core.email.manual_otp import wait_for_manual_otp
        from config import email as _email_cfg
        timeout = int(max_wait if max_wait is not None else (getattr(_email_cfg, "OTP_MAX_WAIT", 180) or 180))
        job_id = None
        try:
            from core.registration import service as svc
            job_id = getattr(svc._THREAD_CTX, "job_id", None)
        except Exception:
            job_id = None
        return wait_for_manual_otp(email, timeout=timeout, job_id=job_id)

    extra_kwargs = {}
    if max_wait is not None:
        extra_kwargs["max_wait"] = max_wait
    if poll_interval is not None:
        extra_kwargs["poll_interval"] = poll_interval
    if settle_seconds is not None:
        extra_kwargs["settle_seconds"] = settle_seconds

    source = legacy.validate_email_source(email_source) if email_source else legacy.resolve_email_source(email)
    from core.email import derivation as email_derivation
    from core.auth.email_guard import begin_generation, checkpoint, current_session
    from core.storage.email.address_allocations import StaleOtpFence

    session = current_session()
    if session is not None and session.email != str(email or "").strip().lower():
        raise StaleOtpFence("验证码目标与当前完整邮箱认证地址不一致")
    checkpoint()
    begin_generation(after_ts)

    if email_derivation.find_binding(email) is not None:
        code = email_derivation.fetch_bound_otp(email, after_ts=after_ts, **extra_kwargs)
        checkpoint()
        return code
    if source == "gptmail":
        from core.email.gptmail.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "cloudflare":
        from core.email.cloudflare.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "email_butler":
        from core.email.email_butler.client import fetch_latest_otp
        code = fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
        checkpoint()
        return code
    if source == "cloudflare_domain":
        from core.email.cloudflare_domain.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "generic_api":
        from core.email.generic_api.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "mailnest":
        from core.email.mailnest.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "cloudmail":
        from core.email.cloudmail.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "remail":
        from core.email.remail.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source in {"mailcode", "xigua"}:
        module = __import__(f"core.email.{source}.client", fromlist=["fetch_latest_otp"])
        return module.fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    if source == "icloud_hide":
        from core.email.icloud_hide.client import fetch_latest_otp
        return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
    from core.email.outlook.client import fetch_latest_otp
    return fetch_latest_otp(email, after_ts=after_ts, **extra_kwargs)
