"""任务配置快照的安全字段投影和历史读取。"""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


_MISSING = object()
_CONFIG_SECRET_PARTS = frozenset({"password", "secret", "token", "cookie", "otp", "authorization"})
_SAFE_PASSWORD_POLICY_KEYS = frozenset({
    # C-owned schema names.
    "ACCOUNT_COMPLETION_PASSWORD_ENABLED",
    "ACCOUNT_PASSWORD_RESET_ENABLED",
    "ACCOUNT_PASSWORD_DRIVER",
    "ACCOUNT_PASSWORD_CHANGE_REFRESH_BEFORE_RESET",
    "ACCOUNT_PASSWORD_PROXY_MODE",
    "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK",
    # Stable execution projections used inside durable task data.
    "password_enabled",
    "password_reset_enabled",
    "password_driver",
    "password_change_refresh_before_reset",
    "password_proxy_mode",
    "auth_password_email_fallback",
})


def _config_key_is_sensitive(*names: str) -> bool:
    """Reject credential values while allowing exact policy/config names."""
    for name in names:
        text = str(name).strip()
        parts = {part for part in text.lower().split("_") if part}
        if parts & {"secret", "token", "cookie", "otp", "authorization"}:
            return True
        # Only the schema/policy names above are safe. Checking for a generic
        # ``proxy``/``enabled``/``driver`` suffix would allow names such as
        # PASSWORD_PROXY_PASSWORD, which are credential material.
        if "password" in parts and text not in _SAFE_PASSWORD_POLICY_KEYS:
            return True
    return False


def _thaw(value: Any) -> Any:
    """Copy immutable config containers without deepcopying mapping proxies."""
    if isinstance(value, Mapping):
        return {key: _thaw(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return {_thaw(item) for item in value}
    return value


def normalize_config_snapshot(
    snapshot: Any,
    *,
    allowlist: Iterable[str] | Mapping[str, str],
) -> dict[str, Any]:
    """Project one immutable non-sensitive config snapshot for a task.

    The configuration owner remains outside the gateway.  This boundary only
    understands the stable C object shape (``revision`` plus ``values``),
    recursively thaws immutable mappings, and copies explicitly allowlisted
    keys.  A mapping allowlist can rename a schema key to the execution key,
    for example ``{"oauth_driver": "CODEX_OAUTH_DRIVER"}``.
    """
    revision = getattr(snapshot, "revision", _MISSING)
    if isinstance(snapshot, Mapping):
        payload = _thaw(snapshot)
        if revision is _MISSING:
            revision = payload.get("revision", payload.get("version", payload.get("config_snapshot_revision", _MISSING)))
        values = payload.get("values")
        if values is None:
            values = payload.get("snapshot")
        if values is None:
            values = payload
    else:
        values = getattr(snapshot, "values", None)
        if not isinstance(values, Mapping):
            as_dict = getattr(snapshot, "as_dict", None)
            values = as_dict() if callable(as_dict) else None
    values = _thaw(values)
    if not isinstance(values, Mapping):
        raise TypeError("配置 snapshot 必须提供 Mapping values")

    if isinstance(allowlist, Mapping):
        pairs = [(str(target), str(source)) for target, source in allowlist.items()]
    else:
        pairs = [(str(key), str(key)) for key in allowlist]
    projected: dict[str, Any] = {}
    for target, source in pairs:
        target = target.strip()
        source = source.strip()
        if not target or not source:
            continue
        if _config_key_is_sensitive(target, source):
            raise ValueError(f"配置 snapshot allowlist 包含敏感字段: {target}")
        if source in values:
            projected[target] = _thaw(values[source])
    if revision is _MISSING:
        revision = values.get("revision", values.get("config_snapshot_revision"))
    if revision is not _MISSING and revision is not None:
        projected["config_snapshot_revision"] = _thaw(revision)
    return projected


def _stored_config_snapshot(run: Mapping[str, Any]) -> dict[str, Any]:
    data = run.get("data")
    if not isinstance(data, Mapping):
        return {}
    value = data.get("config_snapshot")
    return _thaw(value) if isinstance(value, Mapping) else {}
