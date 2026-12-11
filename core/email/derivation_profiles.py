"""已固定子地址收件连接的凭据和可用性。"""
from __future__ import annotations

import os

from core.storage.email.address_allocations import EmailDerivationError


def _profile_credentials(profile: dict) -> dict:
    from config.runtime import read_persisted_values

    reference = str(profile.get("credential_ref") or "")
    password = str(read_persisted_values().get(reference) or os.environ.get(reference) or "").strip()
    if not password:
        raise EmailDerivationError("email_derivation_profile_unavailable", "原收件配置的凭据引用缺失，不能切换当前全局收件账号")
    secret_field = "api_key" if profile["connector"] == "forward_butler" else "password"
    locator = dict(profile.get("inbox_locator") or {})
    if profile["connector"] == "forward_butler":
        from core.email.email_butler.v2 import normalize_base
        locator.update(api_base=normalize_base(locator.get("api_base", "")), api_version=2,
                       credential_ref=reference)
    return {
        **locator, "connector": profile["connector"], secret_field: password,
        "id": profile["id"], "inbox_key": profile["inbox_key"], "revision": profile["revision"],
        **({"require_recipient_evidence": True, 'butler_identity': dict(profile.get('butler_identity') or {})}
           if profile["connector"] == "forward_butler" else {}),
    }


def _butler_locator_valid(locator: dict) -> bool:
    """v2 路由以租约隔离读取，不要求客户端保存物理收件箱。"""
    from core.email.email_butler.v2 import normalize_base, ButlerV2Error
    try:
        normalize_base(str(locator.get('api_base') or ''))
        return True
    except ButlerV2Error:
        return False


def _inventory_profile_usable(profile: dict, source: str, *, secret_cache: dict | None = None) -> bool:
    """新领取只认固定路由及其原密钥引用，不探测网络或当前全局收件账号。"""
    connectors = {"forward_imap", "forward_butler"} if source == "icloud_hide" else {"outlook"}
    if not profile or profile.get("state") != "active" or profile.get("connector") not in connectors:
        return False
    reference = str(profile.get("credential_ref") or "").strip()
    if not reference:
        return False
    if source != "icloud_hide":
        return True
    locator = profile.get("inbox_locator") or {}
    if not isinstance(locator, dict):
        return False
    if profile["connector"] == "forward_butler":
        if not _butler_locator_valid(locator):
            return False
    else:
        if not str(locator.get("server") or "").strip():
            return False
        email = str(locator.get("email") or "").strip()
        if not email.partition("@")[0] or not email.partition("@")[2]:
            return False
        try:
            if not 1 <= int(locator.get("port", 993)) <= 65535:
                return False
        except (TypeError, ValueError):
            return False
    from config.runtime import read_persisted_values
    if secret_cache is None:
        secret_cache = {}
    if "persisted" not in secret_cache:
        secret_cache["persisted"] = read_persisted_values()
    return bool(str(secret_cache["persisted"].get(reference) or os.environ.get(reference) or "").strip())
