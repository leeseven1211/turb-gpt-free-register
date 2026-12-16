# -*- coding: utf-8 -*-
"""无版本协议登录共用步骤；不拥有账号任务或刷新状态机。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from core.auth.protocol.session import BrowserSession

@dataclass(frozen=True)
class ValidateWithRetryDependencies:
    """Capabilities resolved by the domain at this invocation."""
    time: Any
    EmailButlerClientError: Any
    EmailOtpInvalidError: Any
    _ensure_at_otp_sent: Any
    _is_retryable_network_error: Any
    _resend_at_otp: Any
    logger: Any
    mark_otp_failure: Any
    send_email_otp: Any
    validate_email_otp: Any
    wait_for_otp: Any


def _validate_with_retry(session: BrowserSession, email: str, otp_after_ts: float, max_otp_attempts: int | None=None, email_source: str | None=None, *, at_validator: Callable[[str], dict] | None=None, _deps: ValidateWithRetryDependencies) -> dict:
    time = _deps.time
    EmailButlerClientError = _deps.EmailButlerClientError
    EmailOtpInvalidError = _deps.EmailOtpInvalidError
    _ensure_at_otp_sent = _deps._ensure_at_otp_sent
    _is_retryable_network_error = _deps._is_retryable_network_error
    _resend_at_otp = _deps._resend_at_otp
    logger = _deps.logger
    mark_otp_failure = _deps.mark_otp_failure
    send_email_otp = _deps.send_email_otp
    validate_email_otp = _deps.validate_email_otp
    wait_for_otp = _deps.wait_for_otp
    from core.network.at_transport_recovery import current_scope

    if max_otp_attempts is None:
        # 与注册/续跑统一：1 次等待 + OTP_RESEND_COUNT 次重发。
        try:
            from config import email as email_cfg

            max_otp_attempts = 1 + max(0, int(getattr(email_cfg, "OTP_RESEND_COUNT", 1) or 0))
        except Exception:
            max_otp_attempts = 2
    at_scope = current_scope()
    if at_scope is not None:
        # AT 刷新的传输恢复预算更紧：最多两轮。
        max_otp_attempts = min(max_otp_attempts, 2)
        try:
            otp_after_ts = _ensure_at_otp_sent(session, email, otp_after_ts, checkpoint=at_scope.check)
        except Exception as send_exc:
            mark_otp_failure(send_exc, "email_otp_send")
            raise
    current_otp = None
    last_exc: Exception | None = None
    for attempt in range(1, max_otp_attempts + 1):
        otp_operation = "email_otp"
        try:
            if current_otp is None:
                logger.info("[查活] 等待登录 OTP：%s（第 %s/%s 次）", email, attempt, max_otp_attempts)
                current_otp = wait_for_otp(
                    email,
                    after_ts=otp_after_ts,
                    email_source=email_source,
                    # 未指定来源时遵循全局配置，并由取码器解析账号保存的邮箱来源。
                    force_service=True if email_source else None,
                )
            otp_operation = "email_otp_validate"
            if at_scope is not None and at_validator is not None:
                result = at_validator(current_otp)
            else:
                result = validate_email_otp(session, current_otp, sentinel_header=None, so_header=None)
            return result
        except EmailOtpInvalidError as exc:
            mark_otp_failure(exc, otp_operation)
            last_exc = exc
            if attempt >= max_otp_attempts:
                break
            logger.warning("[查活] OTP 无效/过期，重新发送后再取：%s", str(exc)[:180])
            if at_scope is not None:
                at_scope.check()
            resend_started_at = time.time() if at_scope is not None else None
            try:
                if at_scope is not None:
                    _resend_at_otp(session, checkpoint=at_scope.check)
                else:
                    send_email_otp(session)
            except Exception as send_exc:
                mark_otp_failure(send_exc, "email_otp_send")
                raise
            # AT 从发码前收件，避免漏掉请求返回前已投递的新码；其他入口沿用原时间窗。
            otp_after_ts = resend_started_at if resend_started_at is not None else time.time()
            current_otp = None
            time.sleep(1)
        except Exception as exc:
            mark_otp_failure(exc, otp_operation)
            # 无邮件超时允许在原会话重发，不作为 OpenAI 代理的网络故障。
            no_mail_timeout = (
                at_scope is not None
                and otp_operation == "email_otp"
                and isinstance(exc, EmailButlerClientError)
                and exc.error_code == "inbound_code_timeout"
                and exc.status_code in (None, 408)
            )
            if attempt >= max_otp_attempts or not (no_mail_timeout or _is_retryable_network_error(exc)):
                raise
            if at_scope is not None:
                at_scope.check()
            last_exc = exc
            if no_mail_timeout:
                logger.warning("[查活] 等待登录验证码超时，在原会话重新发送后继续等待（%s/%s）", attempt, max_otp_attempts)
            else:
                logger.warning("[查活] 邮箱验证码阶段失败，重新发送后再取（%s/%s）：%s", attempt, max_otp_attempts, str(exc)[:180])
            resend_started_at = time.time() if at_scope is not None else None
            try:
                if at_scope is not None:
                    _resend_at_otp(session, checkpoint=at_scope.check)
                else:
                    send_email_otp(session)
            except Exception as send_exc:
                mark_otp_failure(send_exc, "email_otp_send")
                raise
            otp_after_ts = resend_started_at if resend_started_at is not None else time.time()
            current_otp = None
            time.sleep(1)
    raise last_exc if last_exc else RuntimeError("OTP 验证失败")
