"""Codex OAuth 操作配置快照的兼容读取与投影。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from contracts.operation_drivers import registration_codex_driver


# 配置快照也服务于配置界面。仅将执行需要的字段投影到稳定的任务载荷。
_SNAPSHOT_MISSING = object()
_SNAPSHOT_REVISION_KEY = "config_snapshot_revision"
_ACCOUNT_PROXY_MODE_KEYS = {
    "password": ("ACCOUNT_PASSWORD_PROXY_MODE", "password_proxy_mode"),
    "twofa": ("ACCOUNT_2FA_PROXY_MODE", "twofa_proxy_mode"),
    "plan_check": ("ACCOUNT_PLAN_CHECK_PROXY_MODE", "plan_check_proxy_mode"),
    "live_check": ("ACCOUNT_LIVE_CHECK_PROXY_MODE", "live_check_proxy_mode"),
    "refresh_at": ("ACCOUNT_REFRESH_AT_PROXY_MODE", "refresh_at_proxy_mode"),
    "codex": ("ACCOUNT_CODEX_PROXY_MODE", "codex_proxy_mode"),
}


def _legacy_config_snapshot(driver_override: str | None = None) -> dict:
    """配置快照提供者不可用时，沿用兼容配置。"""
    from config import codex as cfg
    from config import account as account_cfg
    from config import proxy as proxy_cfg
    from config import roxybrowser as roxy_cfg

    driver = str(
        driver_override if driver_override is not None
        else getattr(cfg, "CODEX_OAUTH_DRIVER", "protocol")
    ).strip().lower()
    if driver == "same_as_registration":
        driver = str(getattr(roxy_cfg, "REGISTRATION_DRIVER", "protocol") or "protocol").strip().lower()
        driver = registration_codex_driver(driver)
    return {
        "oauth_driver": driver,
        "auth_source": str(getattr(cfg, "CODEX_AUTH_URL_SOURCE", "cpa") or "cpa").strip().lower(),
        "auto_upload_sub2api": bool(getattr(cfg, "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", False)),
        "phone_enabled": bool(getattr(cfg, "CODEX_PHONE_ENABLED", True)),
        "sms_provider": str(getattr(cfg, "SMS_PROVIDER", "grizzly") or "grizzly").strip().lower(),
        "sms_country": str(getattr(cfg, "SMS_COUNTRY", "") or ""),
        "account_proxy_mode": str(
            getattr(account_cfg, "ACCOUNT_CODEX_PROXY_MODE", None)
            or getattr(proxy_cfg, "ACCOUNT_ACTION_PROXY_MODE", "registration")
            or "registration"
        ),
        "account_proxy_modes": {
            "password": str(getattr(account_cfg, "ACCOUNT_PASSWORD_PROXY_MODE", "registration") or "registration"),
            "twofa": str(getattr(account_cfg, "ACCOUNT_2FA_PROXY_MODE", "registration") or "registration"),
            "plan_check": str(getattr(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "direct") or "direct"),
            "live_check": str(getattr(account_cfg, "ACCOUNT_LIVE_CHECK_PROXY_MODE", "direct") or "direct"),
            "refresh_at": str(getattr(account_cfg, "ACCOUNT_REFRESH_AT_PROXY_MODE", "registration") or "registration"),
            "codex": str(getattr(account_cfg, "ACCOUNT_CODEX_PROXY_MODE", "registration") or "registration"),
        },
    }


def _snapshot_payload(raw: Any) -> tuple[dict, object | None]:
    """将不可变的 ConfigSnapshot 转为普通配置与修订号。

    ``as_dict`` 仅返回配置值，调用前从原对象读取修订号。
    递归转换同时兼容嵌套 ``MappingProxyType``。
    """
    revision = getattr(raw, "revision", _SNAPSHOT_MISSING)
    if isinstance(raw, Mapping):
        payload = _thaw_snapshot_value(raw)
        revision = payload.get("revision", revision)
        if revision is _SNAPSHOT_MISSING or revision is None:
            # 兼容旧快照提供者的映射字段，ConfigSnapshot 仍读取自身修订号。
            revision = payload.get("version")
            if revision is None:
                revision = payload.get("config_version")
        values = payload.get("values")
        if values is None:
            values = payload.get("snapshot")
        values = values if isinstance(values, Mapping) else payload
    else:
        as_dict = getattr(raw, "as_dict", None)
        values = as_dict() if callable(as_dict) else getattr(raw, "values", None)
    if not isinstance(values, Mapping):
        raise TypeError("配置 snapshot 必须提供 Mapping values")
    return _thaw_snapshot_value(values), (
        None if revision is _SNAPSHOT_MISSING else revision
    )


def _thaw_snapshot_value(value: Any) -> Any:
    """逐层转换容器，使映射代理的内容脱离原快照。"""
    if isinstance(value, Mapping):
        return {key: _thaw_snapshot_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_thaw_snapshot_value(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return {_thaw_snapshot_value(item) for item in value}
    return value


def _snapshot_value(values: Mapping[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in values:
            return values[key]
    return default


def _snapshot_text(value: Any, default: str, *, lower: bool = False) -> str:
    text = str(value if value is not None else default).strip()
    return text.lower() if lower else text


def _registration_driver_for_snapshot(values: Mapping[str, Any]) -> str:
    configured = _snapshot_value(
        values,
        "REGISTRATION_DRIVER",
        "registration_driver",
        default=None,
    )
    if configured is None or not str(configured).strip():
        # 旧快照缺少注册驱动时读取兼容配置，标准快照已包含 REGISTRATION_DRIVER。
        try:
            from config import roxybrowser as roxy_cfg

            configured = getattr(roxy_cfg, "REGISTRATION_DRIVER", "protocol")
        except (ImportError, AttributeError):
            configured = "protocol"
    return _snapshot_text(configured, "protocol", lower=True)


def _project_config_snapshot(
    values: Mapping[str, Any],
    revision: object | None,
    *,
    driver_override: str | None = None,
) -> dict[str, Any]:
    """仅投影需要随操作任务持久化的执行配置。"""
    override = driver_override
    configured_driver = _snapshot_value(
        values,
        "CODEX_OAUTH_DRIVER",
        "oauth_driver",
        default="protocol",
    )
    driver = _snapshot_text(
        configured_driver if override is None else override,
        "protocol",
        lower=True,
    )
    if driver == "same_as_registration":
        driver = registration_codex_driver(_registration_driver_for_snapshot(values))

    action_proxy = _snapshot_value(
        values,
        "ACCOUNT_ACTION_PROXY_MODE",
        "account_proxy_mode",
        default="registration",
    )
    codex_proxy = _snapshot_value(
        values,
        "ACCOUNT_CODEX_PROXY_MODE",
        "codex_proxy_mode",
        default=None,
    )
    effective_codex_proxy = codex_proxy
    # Codex 专用代理仍是默认配置，且历史通用代理有显式设置时，沿用旧值。
    if (
        effective_codex_proxy is None
        or (
            str(effective_codex_proxy).strip().lower() in {"", "registration"}
            and str(action_proxy or "").strip().lower() not in {"", "registration"}
        )
    ):
        effective_codex_proxy = action_proxy
    modes: dict[str, str] = {}
    nested_modes = _snapshot_value(values, "account_proxy_modes", default=None)
    if isinstance(nested_modes, Mapping):
        nested_modes = _thaw_snapshot_value(nested_modes)
    else:
        nested_modes = {}
    for name, keys in _ACCOUNT_PROXY_MODE_KEYS.items():
        value = _snapshot_value(values, *keys, default=None)
        if value is None:
            value = _snapshot_value(nested_modes, name, default=None)
        if value is None and name == "codex":
            value = effective_codex_proxy
        if value is None:
            value = "direct" if name in {"plan_check", "live_check"} else "registration"
        modes[name] = str(value or ("direct" if name in {"plan_check", "live_check"} else "registration"))

    output: dict[str, Any] = {
        "oauth_driver": driver,
        "auth_source": _snapshot_text(
            _snapshot_value(values, "CODEX_AUTH_URL_SOURCE", "auth_source", default="cpa"),
            "cpa",
            lower=True,
        ),
        "phone_enabled": bool(_snapshot_value(
            values, "CODEX_PHONE_ENABLED", "phone_enabled", default=True,
        )),
        "sms_provider": _snapshot_text(
            _snapshot_value(values, "SMS_PROVIDER", "sms_provider", default="grizzly"),
            "grizzly",
            lower=True,
        ),
        "sms_country": str(
            _snapshot_value(values, "SMS_COUNTRY", "sms_country", default="") or ""
        ),
        "account_proxy_mode": str(effective_codex_proxy or action_proxy or "registration"),
        "account_proxy_modes": modes,
        "auto_upload_sub2api": bool(_snapshot_value(
            values, "CODEX_OAUTH_AUTO_UPLOAD_SUB2API", "auto_upload_sub2api", default=False,
        )),
    }
    if revision is not None:
        output[_SNAPSHOT_REVISION_KEY] = revision
    return output


def _schema_config_snapshot(driver_override: str | None = None) -> dict | None:
    """调用配置模块的非敏感快照入口。"""
    try:
        from config import schema
    except ImportError:
        return None
    provider = getattr(schema, "non_sensitive_snapshot", None)
    if provider is None:
        return None
    values, revision = _snapshot_payload(provider())
    return _project_config_snapshot(values, revision, driver_override=driver_override)
