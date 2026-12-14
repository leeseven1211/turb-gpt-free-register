"""改密邮箱验证码的发送、读取与请求诊断。"""
from __future__ import annotations

from types import ModuleType

from core.auth.protocol.session import BrowserSession


def send_reset_otp(entry: ModuleType, session: BrowserSession, *, report=None, check=None) -> None:
    headers = session.get_auth_headers(referer=entry._RESET_PAGE)
    response = session.post(entry._SEND_OTP, headers=headers, data="{}", allow_redirects=False)
    if callable(report):
        try:
            report(
                stage="password_reset_otp", state="running", message="重置密码发码请求已返回响应",
                detail=entry.reset_send_response_diagnostics(response, headers),
            )
        except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
            raise
        except Exception:
            pass
    payload = entry.check_reset_response(response, stage="send_otp")
    observe = getattr(session, "observe_payload", None)
    if callable(observe):
        observe(payload)


def _capture_reset_request_error(error: BaseException) -> dict:
    """只提取发码请求的受控诊断，原始异常由 helper 独立写入私有现场。"""
    from core.accounts.password_setup.transport_diagnostics import capture_reset_request_error

    return capture_reset_request_error(
        error, method="POST", endpoint="password_reset_send_otp",
    )


def wait_reset_otp(entry: ModuleType, email: str, after_ts: float, *, check=None) -> str:
    from config import email as email_cfg

    wait = max(1, int(getattr(email_cfg, "OTP_MAX_WAIT", 300) or 300))
    if callable(check):
        check()
    try:
        return entry.wait_for_otp(email, after_ts=after_ts, max_wait=wait)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as exc:  # noqa: BLE001
        raise entry.classify_reset_mailbox_error(exc, stage="wait_otp") from None
