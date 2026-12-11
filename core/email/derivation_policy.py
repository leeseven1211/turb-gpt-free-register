"""邮箱子地址策略及任务快照。"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar

from config import email as email_config

_SUPPORTED_SOURCES = {"icloud_hide", "outlook"}
_POLICY = ContextVar("email_derivation_policy", default=None)


def policy_snapshot() -> dict:
    """只冻结非敏感生成选项，旧绑定不依赖此开关恢复。"""
    raw = getattr(email_config, "EMAIL_DERIVATION_SOURCES", "icloud_hide")
    sources = raw.replace(";", ",").split(",") if isinstance(raw, str) else list(raw or [])
    return {
        "enabled": bool(getattr(email_config, "EMAIL_DERIVATION_ENABLED", False)),
        "sources": list(dict.fromkeys(str(value).strip() for value in sources if str(value).strip())),
        "max_children": max(1, int(getattr(email_config, "EMAIL_DERIVATION_MAX_CHILDREN", 3) or 3)),
        "tag_length": max(4, min(24, int(getattr(email_config, "EMAIL_DERIVATION_TAG_LENGTH", 6) or 6))),
    }


@contextmanager
def use_policy(policy: dict | None):
    """同线程的一次领取使用任务入队时的策略。"""
    token = _POLICY.set(dict(policy) if isinstance(policy, dict) else None)
    try:
        yield
    finally:
        _POLICY.reset(token)


def enabled_for(source: str, *, policy: dict | None = None) -> bool:
    selected = policy if isinstance(policy, dict) else (_POLICY.get() or policy_snapshot())
    return bool(selected.get("enabled") and source in selected.get("sources", []))
