"""邮箱换绑远端响应与本地准备的异常分类。"""
from __future__ import annotations

import re


class _RemoteRequestError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        http_status: int | None = None,
        remote_error_code: str | None = None,
        response_content_type: str | None = None,
        response_server: str | None = None,
        cf_mitigated: bool = False,
        cf_ray_present: bool = False,
        response_error_shape: str | None = None,
        response_error_hints: tuple[str, ...] | list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.http_status = int(http_status) if http_status is not None else None
        self.remote_error_code = str(remote_error_code or "").strip() or None
        self.response_content_type = str(response_content_type or "").strip() or None
        self.response_server = str(response_server or "").strip() or None
        self.cf_mitigated = bool(cf_mitigated)
        self.cf_ray_present = bool(cf_ray_present)
        self.response_error_shape = str(response_error_shape or "").strip() or None
        self.response_error_hints = tuple(
            hint for hint in response_error_hints or ()
            if hint in {
                "account", "already_in_use", "domain", "email", "invalid", "not_allowed",
                "not_supported", "phone", "rate_limit", "too_new", "verification",
            }
        )


class RemoteRequestRejected(_RemoteRequestError):
    """The remote endpoint returned an explicit, safe rejection."""

    remote_response_observed = True


class RemoteRequestUnknown(_RemoteRequestError):
    """The transport result crossed a write boundary but is not known."""

    request_unknown = True


class LocalRequestPrepareError(RuntimeError):
    """请求尚未发出时的本地准备失败，不应记作远端结果未知。"""

    def __init__(self, phase: str, exception_type: str):
        self.phase = phase if phase in {"begin", "verify"} else "request"
        super().__init__(f"{self.phase} 请求本地准备失败：{exception_type}")


def _safe_local_failure_message(stage: str, exc: BaseException) -> str:
    """保留可定位错误，不复制供应商路径或邮箱地址。"""
    raw = str(exc or "")
    if isinstance(exc, LocalRequestPrepareError):
        category = f"{exc.phase} 请求本地准备失败"
    elif "EmailButler" in raw or "email_butler" in raw:
        category = "Email Butler 领取失败"
    elif "邮箱池" in raw or "邮箱来源" in raw:
        category = "邮箱来源领取失败"
    else:
        category = type(exc).__name__
    match = re.search(r"\bHTTP\s+([1-5]\d{2})\b", raw, flags=re.IGNORECASE)
    status_suffix = f"（HTTP {match.group(1)}）" if match else ""
    return f"{str(stage or '邮箱换绑失败')}: {category}{status_suffix}"
