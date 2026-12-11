"""邮箱换绑拒绝响应的解析与脱敏。"""
from __future__ import annotations

from typing import Any


class EmailChangeResponse:
    """从响应中提取用于错误分类的结构、代码和元数据。"""

    @staticmethod
    def _response_payload(response: Any) -> Any:
        try:
            return response.json()
        except Exception:
            return None

    @staticmethod
    def _safe_error_hints(value: Any) -> tuple[str, ...]:
        text = str(value or "").strip().lower()
        if not text:
            return ()
        hints: set[str] = set()
        if "email" in text:
            hints.add("email")
        if "domain" in text:
            hints.add("domain")
        if "account" in text:
            hints.add("account")
        if any(marker in text for marker in (
            "not allowed", "cannot be used", "can't be used", "not eligible", "forbidden",
            "blocked", "prohibited", "policy",
        )):
            hints.add("not_allowed")
        if "not supported" in text:
            hints.add("not_supported")
        if "already" in text and any(marker in text for marker in ("used", "exists", "registered")):
            hints.add("already_in_use")
        if any(marker in text for marker in ("invalid", "malformed", "format", "valid email")):
            hints.add("invalid")
        if any(marker in text for marker in ("verify", "verification")):
            hints.add("verification")
        if "phone" in text:
            hints.add("phone")
        if any(marker in text for marker in ("too many", "rate limit", "rate-limit")):
            hints.add("rate_limit")
        if any(marker in text for marker in ("too new", "too recent", "not old enough")):
            hints.add("too_new")
        return tuple(sorted(hints))

    @staticmethod
    def _error_code_from_hints(hints: tuple[str, ...]) -> str:
        hint_set = set(hints)
        if {"email", "domain", "not_allowed"}.issubset(hint_set):
            return "email_domain_rejected"
        if {"email", "already_in_use"}.issubset(hint_set):
            return "email_already_in_use"
        if {"email", "invalid"}.issubset(hint_set):
            return "invalid_email"
        if {"account", "too_new"}.issubset(hint_set):
            return "email_change_account_too_new"
        if "email" in hint_set and "not_supported" in hint_set:
            return "email_change_not_supported"
        if "email" in hint_set and "verification" in hint_set:
            return "email_change_verification_required"
        if "email" in hint_set and "not_allowed" in hint_set:
            return "email_change_not_allowed"
        if "rate_limit" in hint_set:
            return "email_change_rate_limited"
        return ""

    @classmethod
    def _response_error_hints(cls, response: Any) -> tuple[str, ...]:
        payload = cls._response_payload(response)
        values: list[str] = []

        def collect(value: Any, depth: int = 0) -> None:
            if depth > 4 or len(values) >= 40:
                return
            if isinstance(value, dict):
                for item in value.values():
                    collect(item, depth + 1)
            elif isinstance(value, (list, tuple)):
                for item in value[:20]:
                    collect(item, depth + 1)
            elif isinstance(value, str):
                values.append(value)

        collect(payload)
        return tuple(sorted({hint for value in values for hint in cls._safe_error_hints(value)}))

    @classmethod
    def _response_error_code(cls, response: Any) -> str:
        payload = cls._response_payload(response)
        if not isinstance(payload, dict):
            return ""

        codes: list[Any] = [payload.get("code"), payload.get("error_code")]
        messages: list[Any] = []
        types: list[Any] = []

        def collect(value: Any) -> None:
            if isinstance(value, dict):
                codes.extend((value.get("code"), value.get("error_code")))
                messages.extend((value.get("message"), value.get("msg")))
                types.append(value.get("type"))
                nested = value.get("detail")
                if nested is not None:
                    collect(nested)
            elif isinstance(value, list):
                for item in value[:5]:
                    collect(item)
            elif isinstance(value, str):
                messages.append(value)

        collect(payload.get("error"))
        collect(payload.get("detail"))
        for candidate in [*codes, *messages, *types]:
            error_code = cls._safe_error_code(candidate)
            if error_code:
                return error_code
        return cls._error_code_from_hints(cls._response_error_hints(response))

    @staticmethod
    def _safe_response_metadata(response: Any) -> dict[str, Any]:
        raw_headers = getattr(response, "headers", None) or {}
        headers = {str(key).lower(): str(value) for key, value in raw_headers.items()}
        content_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        if len(content_type) > 80 or not all(
            char.isalnum() or char in ".+-/" for char in content_type
        ):
            content_type = ""
        server = headers.get("server", "").strip().lower()
        if len(server) > 80 or not all(
            char.isalnum() or char in " ._+-/" for char in server
        ):
            server = ""
        return {
            "response_content_type": content_type or None,
            "response_server": server or None,
            "cf_mitigated": bool(headers.get("cf-mitigated")),
            "cf_ray_present": bool(headers.get("cf-ray")),
        }
