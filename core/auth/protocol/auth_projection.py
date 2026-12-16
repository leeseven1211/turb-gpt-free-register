"""认证页面与 factor 的无 I/O 投影。"""
from datetime import datetime
from urllib.parse import parse_qs, urlparse

_OTP_MARKERS = ("email-verification", "email_otp", "email otp", "one-time code", "验证码")
_MFA_MARKERS = ("mfa-challenge", "mfa_challenge", "totp", "multi-factor")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _extract_continue_url(result: dict | None) -> str:
    if not isinstance(result, dict):
        return ""
    page = result.get("page") or {}
    page = page if isinstance(page, dict) else {}
    return str(
        result.get("continue_url")
        or result.get("external_url")
        or result.get("url")
        or page.get("continue_url")
        or page.get("external_url")
        or page.get("url")
        or ""
    ).strip()


def _page_type(result: dict | None) -> str:
    if not isinstance(result, dict):
        return ""
    page = result.get("page") or {}
    return str(page.get("type") or "").strip().lower() if isinstance(page, dict) else ""


def _extract_factor_id(result: dict | None, continue_url: str = "") -> str:
    if isinstance(result, dict):
        candidates = [result.get("factor_id"), result.get("factorId"), result.get("id")]
        page = result.get("page") or {}
        if isinstance(page, dict):
            candidates.extend((page.get("factor_id"), page.get("factorId")))
            payload = page.get("payload") or {}
            if isinstance(payload, dict):
                candidates.extend((payload.get("factor_id"), payload.get("factorId"), payload.get("id")))
        for value in candidates:
            if str(value or "").strip():
                return str(value).strip()
    parsed = urlparse(str(continue_url or ""))
    query = parse_qs(parsed.query)
    for key in ("factor_id", "factorId", "id"):
        if query.get(key) and str(query[key][0] or "").strip():
            return str(query[key][0]).strip()
    if "/mfa-challenge/" in str(continue_url):
        return str(continue_url).rstrip("/").rsplit("/", 1)[-1]
    return ""


def _is_mfa(result: dict | None, continue_url: str = "") -> bool:
    value = " ".join((str(continue_url or ""), _page_type(result))).lower()
    return any(marker in value for marker in _MFA_MARKERS)


def _is_email_otp(result: dict | None, continue_url: str = "") -> bool:
    value = " ".join((str(continue_url or ""), _page_type(result))).lower()
    return any(marker in value for marker in _OTP_MARKERS)
