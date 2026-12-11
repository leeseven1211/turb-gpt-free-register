"""查活与刷新 AT 的配置解释及部署能力校验。"""
from __future__ import annotations

from types import ModuleType

from config.operation_drivers import REFRESH_AT_INTERNAL_DRIVERS


_REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER = {
    driver: version for version, driver in REFRESH_AT_INTERNAL_DRIVERS.items()
}


def _snapshot_value(snapshot, key: str, default=None):
    if isinstance(snapshot, dict) and key in snapshot:
        return snapshot[key]
    return default


def _roxy_fallback_enabled(entry: ModuleType, config_snapshot: dict | None = None) -> bool:
    # 通过 config.proxy 读取，保证 WebUI 写入 .env 后 reload_all() 能立即生效。
    if config_snapshot is not None:
        return bool(entry._snapshot_value(config_snapshot, "roxy_fallback_enabled", True))
    from config import proxy as proxy_config

    return bool(getattr(proxy_config, "LIVE_CHECK_ROXY_FALLBACK_ENABLED", True))


def _resolve_refresh_driver(
    entry: ModuleType, requested: str | None = None, *, config_snapshot: dict | None = None,
) -> str:
    """Resolve and freeze the explicit AT-refresh implementation for one task."""
    from config import account as account_config
    from core.auth.protocol.version import resolve_protocol_version

    value = None if requested is None else str(requested or "").strip().lower()
    if value in {"browser_roxy", "roxy"}:
        return "browser_roxy"
    if value in {"rust", "sentinel_rs", "sentinel-rs"}:
        return "rust"
    configured_driver = str(entry._snapshot_value(
        config_snapshot, "refresh_driver", getattr(account_config, "ACCOUNT_AT_REFRESH_DRIVER", "protocol"),
    ) or "protocol").strip().lower()
    if value is None and configured_driver == "browser_roxy":
        return "browser_roxy"
    if value is None and configured_driver in {"rust", "sentinel_rs", "sentinel-rs"}:
        return "rust"
    legacy_v2_alias = value == "protocol_v2"
    if value is None:
        try:
            version = resolve_protocol_version(
                "refresh_at", requested=entry._snapshot_value(config_snapshot, "refresh_protocol_version"),
            )
        except ValueError as exc:
            entry.logger.warning("[查活] 协议版本配置无效，刷新 AT 回落 v1：%s", exc)
            version = "v1"
    else:
        version = entry.REFRESH_AT_VERSION_ALIASES.get(value)
        if version is None:
            entry.logger.warning("[查活] 不支持的刷新 AT 版本/驱动 %r，回落 v1", value)
            version = "v1"

    # Only the old literal driver name keeps the old kill-switch semantics.
    # The new OPENAI_PROTOCOL_VERSION=v2 is the explicit replacement and must
    # not be silently disabled by a stale compatibility flag.
    if legacy_v2_alias and not bool(getattr(account_config, "ACCOUNT_AUTH_V2_ENABLED", False)):
        entry.logger.warning("[查活] 旧配置 protocol_v2 未开启兼容开关，刷新 AT 回落 v1")
        version = "v1"
    version = resolve_protocol_version("refresh_at", requested=version)
    return entry.REFRESH_AT_INTERNAL_DRIVERS.get(version, entry.REFRESH_AT_INTERNAL_DRIVERS["v1"])


def _refresh_protocol_version(entry: ModuleType, refresh_driver: str | None) -> str | None:
    """Expose the stable public version for a legacy internal driver value."""
    selected = str(refresh_driver or "").strip().lower()
    if refresh_driver is None or selected in {"browser_roxy", "rust", "sentinel_rs", "sentinel-rs"}:
        return None if selected == "browser_roxy" else ("rust" if selected else None)
    return entry._REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER.get(selected, "v1")


def _refresh_driver_request(entry: ModuleType, refresh_driver: str | None) -> str | None:
    """保留浏览器驱动，同时兼容旧任务使用的协议版本字段。"""
    selected = str(refresh_driver or "").strip().lower()
    if selected in {"browser_roxy", "rust", "sentinel_rs", "sentinel-rs"}:
        return "browser_roxy" if selected == "browser_roxy" else "rust"
    return entry._refresh_protocol_version(refresh_driver)


def deployment_unavailable(
    entry: ModuleType, *, force_refresh: bool, driver: str | None = None, config_snapshot: dict | None = None,
) -> dict | None:
    """按已经解析的查活/刷新驱动在业务开始前检查部署能力。"""
    from core.runtime.capabilities import browser_operation_unavailable

    selected = (
        entry._resolve_refresh_driver(driver, config_snapshot=config_snapshot)
        if force_refresh else driver or entry._snapshot_value(config_snapshot, "live_check_driver")
    )
    return browser_operation_unavailable(
        selected or "protocol_current",
        browser_fallback_enabled=force_refresh and entry._roxy_fallback_enabled(config_snapshot),
        fallback_setting="LIVE_CHECK_ROXY_FALLBACK_ENABLED",
    )


def configured_refresh_unavailable(entry: ModuleType, config_snapshot: dict) -> dict | None:
    """检查批次配置默认的刷新驱动，账号例外在逐目标准备时处理。"""
    selected = entry._resolve_refresh_driver(config_snapshot=config_snapshot)
    return entry.deployment_unavailable(force_refresh=True, driver=selected, config_snapshot=config_snapshot)


def _resolve_at_refresh_country(*, account_id: int, email: str, config_snapshot: dict | None) -> str:
    """独立 AT 操作在登录前固定本轮国家；旧快照缺字段时沿用注册国家。"""
    from config import account as account_config
    from config.countries import ISO_3166_ALPHA2

    policy = (
        config_snapshot.get("refresh_at_country", "")
        if isinstance(config_snapshot, dict)
        else getattr(account_config, "ACCOUNT_AT_REFRESH_COUNTRY", "")
    )
    country = str(policy or "").strip().upper()
    if country:
        if country not in ISO_3166_ALPHA2:
            raise ValueError("AT 刷新国家必须为有效的 ISO 两位国家代码，或留空跟随注册国家")
        return country
    from core.proxy.account_routes import resolve_account_region

    return resolve_account_region(account_id=account_id, email=email)
