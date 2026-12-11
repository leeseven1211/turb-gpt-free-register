"""换绑操作类型、配置快照及代理来源。"""
from __future__ import annotations

import logging
from typing import Any, Mapping

logger = logging.getLogger('core.email_change_service')


EMAIL_CHANGE_TASK_TYPE = "email_change"
EMAIL_CHANGE_SOURCE_SYSTEM = "native_operations"
EMAIL_CHANGE_RESOURCE_FAMILY = "openai_interactive"
EMAIL_CHANGE_LIVE_RESOURCE_FAMILY = "email_change_live_check"
EMAIL_CHANGE_MAX_DUPLICATE_TARGET_REACQUISITIONS = 10

EMAIL_CHANGE_CONFIG_ALLOWLIST = {
    "email_change_enabled": "ACCOUNT_EMAIL_CHANGE_ENABLED",
    "email_change_proxy_mode": "ACCOUNT_EMAIL_CHANGE_PROXY_MODE",
    "auth_profile_mode": "ACCOUNT_AUTH_PROFILE_MODE",
    "protocol_version": "OPENAI_PROTOCOL_VERSION",
    "email_derivation_enabled": "EMAIL_DERIVATION_ENABLED",
    "email_derivation_sources": "EMAIL_DERIVATION_SOURCES",
    "email_derivation_max_children": "EMAIL_DERIVATION_MAX_CHILDREN",
    "email_derivation_tag_length": "EMAIL_DERIVATION_TAG_LENGTH",
}


def _config_snapshot():
    from config.schema import get_config_snapshot

    return get_config_snapshot()


def _captured_proxy_source(snapshot: Mapping[str, Any] | None) -> str | None:
    value = snapshot.get("email_change_proxy_mode") if isinstance(snapshot, Mapping) else None
    if value:
        return str(value).strip().lower()
    try:
        from core.proxy.account_routes import account_action_proxy_mode

        return str(account_action_proxy_mode("email-change") or "").strip() or None
    except Exception:
        logger.exception("读取邮箱换绑代理来源失败")
        return None
