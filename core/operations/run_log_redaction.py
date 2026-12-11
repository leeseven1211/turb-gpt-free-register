"""运行日志脱敏、历史字段保护和写入裁剪。"""
from __future__ import annotations

import re
from typing import Any

_SECRET_PARTS = ("password", "otp", "secret", "authorization", "cookie", "token")
_PRIVATE_IDENTIFIER_KEYS = frozenset({
    "device_id",
    "session_id",
    "session_identifiers",
    "sentinel_sid",
    "oai_session_id",
    "oai-client-auth-session",
    "auth_session_logging_id",
    "datadog_trace_id",
    "datadog_parent_id",
    "react_listening_key",
    "react_container_key",
    "react_resources_key",
    "proxy_lease_id",
    "profile_key",
    "roxy_profile_id",
    "roxy_debugger_address",
    "roxy_webdriver_url",
    "roxy_ws_endpoint",
    "roxy_browser_instance_id",
})
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}\b")
_BEARER_RE = re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/-]{12,}")
_PROXY_RE = re.compile(r"(?P<scheme>https?://)[^/@\s]+@", re.IGNORECASE)
_TEXT_IDENTIFIER_RE = re.compile(
    r"(?i)\b(device[_ -]?id|session[_ -]?id|sentinel[_ -]?sid|"
    r"(?:oai|auth[_ -]?session|datadog)[_ -]?(?:session|parent|trace)[_ -]?id|"
    r"proxy[_ -]?lease[_ -]?id|profile[_ -]?key|roxy[_ -]?(?:profile|debugger|webdriver|ws)[_ -]?(?:id|address|url|endpoint))\b"
    r"\s*[:=]\s*([^\s,;]+)"
)
_TEXT_SECRET_RE = re.compile(
    r"(?i)\b(password|passcode|otp|one[-_ ]time[ -]code|secret|token|access[_ -]?token|refresh[_ -]?token|authorization|cookie)\b"
    r"\s*[:=]\s*([^\s,;]+)"
)
_CHINESE_OTP_RE = re.compile(r"(?:邮箱)?验证码\s*[:=：]\s*([^\s,;，；]+)")
_CLIENT_AUTH_SESSION_RE = re.compile(
    r"\"?oai[-_ ]client[-_ ]auth[-_ ]session\"?\s*[:=：]\s*.*$",
    re.IGNORECASE | re.DOTALL,
)


def redact_text(value: Any, limit: int | None = 4000) -> str:
    from core.operations import run_log

    text = str(value or "")
    text = run_log._JWT_RE.sub("[REDACTED_TOKEN]", text)
    text = run_log._BEARER_RE.sub("Bearer [REDACTED]", text)
    text = run_log._PROXY_RE.sub(r"\g<scheme>***@", text)
    text = run_log._TEXT_IDENTIFIER_RE.sub(lambda match: f"{match.group(1)}=[REDACTED]", text)
    text = run_log._TEXT_SECRET_RE.sub(lambda match: f"{match.group(1)}=[REDACTED]", text)
    text = run_log._CHINESE_OTP_RE.sub("验证码=[REDACTED]", text)
    text = run_log._CLIENT_AUTH_SESSION_RE.sub("oai-client-auth-session=[REDACTED]", text)
    return text if limit is None else text[: max(0, int(limit))]


def scrub(value: Any, depth: int = 0) -> Any:
    from core.operations import run_log

    if depth > 5:
        return "[truncated]"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:100]:
            key = str(raw_key)[:100]
            lowered = key.lower()
            if lowered in run_log._PRIVATE_IDENTIFIER_KEYS or any(part in lowered for part in run_log._SECRET_PARTS):
                continue
            if lowered in {"proxy", "proxy_url", "proxy_used"}:
                result[key] = run_log.redact_text(raw_value, 500)
            else:
                result[key] = run_log.scrub(raw_value, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [run_log.scrub(item, depth + 1) for item in list(value)[:100]]
    if isinstance(value, (str, bytes)):
        return run_log.redact_text(value)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return run_log.redact_text(value, 1000)


def _scrub_complete(value: Any, *, truncations: list | None = None, path: str = "fields", depth: int = 0) -> Any:
    """日志专用完整脱敏；旧 scrub 的默认裁剪契约保持不变。

    新写字段受深度、条目数与文本大小限制，明确记录裁剪位置；读历史正文
    不重复应用写入限制，避免把已经保存的异常堆栈无声裁掉。
    """
    from core.operations import run_log

    writing = truncations is not None
    def mark(reason):
        if writing:
            truncations.append({"path": path, "reason": reason})
    if writing and depth > 5:
        mark("field_depth_limit")
        return "[truncated]"
    if isinstance(value, dict):
        result = {}
        for index, (raw_key, raw_value) in enumerate(value.items()):
            if writing and index >= 100:
                mark("field_items_limit")
                break
            key = str(raw_key)
            lowered = key.lower()
            if lowered in run_log._PRIVATE_IDENTIFIER_KEYS or any(part in lowered for part in run_log._SECRET_PARTS):
                continue
            result[key] = run_log._scrub_complete(raw_value, truncations=truncations, path=f"{path}.{key}", depth=depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        if writing and len(value) > 100:
            mark("field_items_limit")
        values = value[:100] if writing else value
        return [run_log._scrub_complete(item, truncations=truncations, path=f"{path}[{index}]", depth=depth + 1)
                for index, item in enumerate(values)]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    text = run_log.redact_text(value, None)
    if writing and len(text) > 16000:
        mark("field_text_limit")
        return text[:16000]
    return text
