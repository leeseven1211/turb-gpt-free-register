"""查活与刷新 AT 的配置解释及历史快照迁移。"""
from __future__ import annotations

from collections.abc import Mapping
from types import ModuleType

from config.operation_drivers import REFRESH_AT_HISTORICAL_VERSIONS, REFRESH_AT_LEGACY_ALIASES

_REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER = REFRESH_AT_HISTORICAL_VERSIONS
_RETIRED_KEYS = frozenset({
    "refresh_protocol_version", "protocol_version", "auth_v2_enabled",
    "OPENAI_PROTOCOL_VERSION", "ACCOUNT_TOKEN_REFRESH_DRIVER", "ACCOUNT_AUTH_V2_ENABLED",
})
_DRIVER_KEYS = ("refresh_driver", "at_refresh_driver", "token_refresh_driver")


def _snapshot_value(snapshot, key: str, default=None):
    return snapshot.get(key, default) if isinstance(snapshot, Mapping) else default


def normalize_refresh_request(requested: str | None) -> str:
    """仅在新请求边界归一历史别名，不用于解释已冻结的任务。"""
    selected = str(requested or "").strip().lower()
    if selected in {"browser_roxy", "roxy"}:
        return "browser_roxy"
    if selected in {"rust", "sentinel_rs", "sentinel-rs"}:
        return "rust"
    if selected == "protocol" or selected in REFRESH_AT_LEGACY_ALIASES:
        return "protocol"
    raise ValueError("刷新 AT 驱动只支持 protocol、browser_roxy 或 rust")


def retired_refresh_snapshot(snapshot, driver: str | None = None) -> bool:
    """识别退役的冻结选择器；Rust/Roxy 不受历史全局版本字段影响。"""
    values = snapshot if isinstance(snapshot, Mapping) else {}
    children = values.get("child_execution")
    if driver is None and isinstance(children, Mapping):
        refresh_child = children.get("refresh_at")
        if isinstance(refresh_child, Mapping) and retired_refresh_snapshot(refresh_child):
            return True
    selected = str(driver or next((values[key] for key in _DRIVER_KEYS if values.get(key)), "")).strip().lower()
    if selected in {"browser_roxy", "roxy", "rust", "sentinel_rs", "sentinel-rs"}:
        return False
    if selected in REFRESH_AT_HISTORICAL_VERSIONS:
        return True
    if any(key in values for key in _RETIRED_KEYS):
        return True
    return False


def migrate_refresh_snapshot(snapshot) -> dict:
    """仅为新 Run 复制并迁移刷新选择器，保留其他冻结策略。"""
    original = dict(snapshot or {})
    result = {key: value for key, value in original.items() if key not in _RETIRED_KEYS}
    if retired_refresh_snapshot(original):
        result.setdefault("auth_profile_mode", "current")
        if not any(original.get(key) for key in _DRIVER_KEYS):
            result["at_refresh_driver" if "protocol_version" in original else "refresh_driver"] = "protocol"
    for key in _DRIVER_KEYS:
        if key in result:
            result[key] = normalize_refresh_request(result[key])
    children = result.get("child_execution")
    if isinstance(children, Mapping) and isinstance(children.get("refresh_at"), Mapping):
        result["child_execution"] = {**children, "refresh_at": migrate_refresh_snapshot(children["refresh_at"])}
    return result


def _roxy_fallback_enabled(entry: ModuleType, config_snapshot: dict | None = None) -> bool:
    if config_snapshot is not None:
        return bool(entry._snapshot_value(config_snapshot, "roxy_fallback_enabled", True))
    from config import proxy as proxy_config
    return bool(getattr(proxy_config, "LIVE_CHECK_ROXY_FALLBACK_ENABLED", True))


def _resolve_refresh_driver(entry: ModuleType, requested: str | None = None, *, config_snapshot=None) -> str:
    from config import account as account_config
    selected = requested
    if selected is None:
        selected = entry._snapshot_value(
            config_snapshot, "refresh_driver", getattr(account_config, "ACCOUNT_AT_REFRESH_DRIVER", "protocol"),
        )
    return normalize_refresh_request(selected)


def _refresh_protocol_version(entry: ModuleType, refresh_driver: str | None) -> str | None:
    """仅供历史展示读取旧版本；当前驱动不生成版本。"""
    return REFRESH_AT_HISTORICAL_VERSIONS.get(str(refresh_driver or "").strip().lower())


def _refresh_driver_request(entry: ModuleType, refresh_driver: str | None) -> str | None:
    return None if refresh_driver is None else normalize_refresh_request(refresh_driver)


def deployment_unavailable(entry: ModuleType, *, force_refresh: bool, driver=None, config_snapshot=None):
    from core.runtime.capabilities import browser_operation_unavailable
    selected = (entry._resolve_refresh_driver(driver, config_snapshot=config_snapshot)
                if force_refresh else driver or entry._snapshot_value(config_snapshot, "live_check_driver"))
    return browser_operation_unavailable(
        selected or "protocol_current",
        browser_fallback_enabled=force_refresh and entry._roxy_fallback_enabled(config_snapshot),
        fallback_setting="LIVE_CHECK_ROXY_FALLBACK_ENABLED",
    )


def configured_refresh_unavailable(entry: ModuleType, config_snapshot: dict) -> dict | None:
    selected = entry._resolve_refresh_driver(config_snapshot=config_snapshot)
    return entry.deployment_unavailable(force_refresh=True, driver=selected, config_snapshot=config_snapshot)


def _resolve_at_refresh_country(*, account_id: int, email: str, config_snapshot: dict | None) -> str:
    from config import account as account_config
    from config.countries import ISO_3166_ALPHA2
    policy = (config_snapshot.get("refresh_at_country", "") if isinstance(config_snapshot, dict)
              else getattr(account_config, "ACCOUNT_AT_REFRESH_COUNTRY", ""))
    country = str(policy or "").strip().upper()
    if country:
        if country not in ISO_3166_ALPHA2:
            raise ValueError("AT 刷新国家必须为有效的 ISO 两位国家代码，或留空跟随注册国家")
        return country
    from core.proxy.account_routes import resolve_account_region
    return resolve_account_region(account_id=account_id, email=email)
