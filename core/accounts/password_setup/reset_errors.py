"""协议密码重置的共享错误字段与消息。"""
from __future__ import annotations

import re
from typing import Any


_SAFE_CODE = re.compile(r"^[a-z][a-z0-9_.-]{0,100}$")


class ProtocolPasswordResetError(RuntimeError):
    """改密外围错误，字段稳定且消息不携带上游正文。"""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        stage: str,
        category: str = "auth",
        cause_code: str = "",
        retryable: bool = False,
        request_unknown: bool = False,
        detail: dict | None = None,
    ):
        self.code = str(code or "password_reset_failed")
        self.message = _safe_message(message or self.code)
        self.stage = str(stage or "unknown")
        self.category = str(category or "auth")
        self.cause_code = str(cause_code or "")
        self.retryable = bool(retryable)
        self.request_unknown = bool(request_unknown)
        self.detail = dict(detail) if isinstance(detail, dict) else None
        super().__init__(f"{self.code}: {self.message}（阶段={self.stage}）")


def _safe_message(value: Any) -> str:
    text = re.sub(r"[\x00-\x1f\x7f]", " ", str(value or ""))
    return re.sub(r"\s+", " ", text).strip()[:240] or "改密请求失败"


def _error(
    code: str,
    message: str,
    *,
    stage: str,
    category: str = "auth",
    cause_code: str = "",
    retryable: bool = False,
    request_unknown: bool = False,
    detail: dict | None = None,
) -> ProtocolPasswordResetError:
    return ProtocolPasswordResetError(
        code,
        message,
        stage=stage,
        category=category,
        cause_code=cause_code,
        retryable=retryable,
        request_unknown=request_unknown,
        detail=detail,
    )
