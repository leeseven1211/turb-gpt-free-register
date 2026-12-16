"""普通完整 Rust 档案的身份 Cookie 补种与成功结果围栏。"""
from __future__ import annotations

import time

from .bridge import SentinelRsResultInvalid

_COOKIE_HOSTS = {"chatgpt.com", "auth.openai.com", "sentinel.openai.com"}


def _trusted_device_cookie(cookie: dict) -> bool:
    return (str(cookie.get("name") or "").strip().lower() == "oai-did"
            and str(cookie.get("domain") or "").strip().lstrip(".").lower() in _COOKIE_HOSTS)


def _active_device_id(cookie: dict, now: float) -> str | None:
    if not _trusted_device_cookie(cookie):
        return None
    expires = cookie.get("expires")
    if type(expires) in (int, float) and expires <= now:
        return None
    value = cookie.get("value")
    return value if isinstance(value, str) and value else None


def seed_identity_cookies(cookies: tuple, device_id: str) -> tuple:
    """身份 Cookie 不携带登录凭据；有效冲突先失败，过期 DID 可重新补种。"""
    now = time.time()
    for cookie in cookies:
        observed = _active_device_id(cookie, now)
        if observed is not None and observed != device_id:
            raise SentinelRsResultInvalid("sentinel_rs_refresh_cookie_device_id_mismatch")
    retained = tuple(cookie for cookie in cookies if not _trusted_device_cookie(cookie))
    return retained + tuple({
        "name": "oai-did", "value": device_id, "domain": domain, "path": "/", "secure": True,
    } for domain in (".chatgpt.com", ".auth.openai.com"))


def verify_refresh_identity(payload: dict, device_id: str) -> None:
    """成功结果必须先通过身份核对，才能保存快照、会话或调用成功回调。"""
    observed = payload.get("device_id")
    if not isinstance(observed, str) or not observed:
        raise SentinelRsResultInvalid("sentinel_rs_refresh_result_device_id_missing")
    if observed != device_id:
        raise SentinelRsResultInvalid("sentinel_rs_refresh_result_device_id_mismatch")
    snapshot = payload.get("device_snapshot")
    if isinstance(snapshot, dict):
        observed = snapshot.get("device_id")
        if not isinstance(observed, str) or not observed:
            raise SentinelRsResultInvalid("sentinel_rs_refresh_result_device_id_missing")
        if observed != device_id:
            raise SentinelRsResultInvalid("sentinel_rs_refresh_result_device_id_mismatch")
    now = time.time()
    for cookie in payload.get("cookies") or []:
        if not isinstance(cookie, dict):
            continue
        observed = _active_device_id(cookie, now)
        if observed is not None and observed != device_id:
            raise SentinelRsResultInvalid("sentinel_rs_refresh_result_device_id_mismatch")
