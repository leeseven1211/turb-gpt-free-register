"""套餐查询的稳定配置、快照取值和受理线路材料。"""
from __future__ import annotations


# 只冻结稳定且非敏感的设置；线路地址和凭证仍由运行时资源入口持有。
def build_plan_config_allowlist(live_config_allowlist: dict[str, str]) -> dict[str, str]:
    return {
        **live_config_allowlist,
        "plan_check_timeout": "PLAN_CHECK_TIMEOUT",
        "plan_check_max_attempts": "PLAN_CHECK_MAX_ATTEMPTS",
        "plan_check_retry_delay": "PLAN_CHECK_RETRY_DELAY",
        "registration_recheck_delay": "PLAN_CHECK_REGISTRATION_RECHECK_DELAY",
        "min_interval": "PLAN_CHECK_MIN_INTERVAL",
        "jitter": "PLAN_CHECK_JITTER",
        "route_source": "ACCOUNT_PLAN_CHECK_PROXY_MODE",
        "driver": "ACCOUNT_PLAN_CHECK_DRIVER",
        "proxy_allow_reuse": "PLAN_CHECK_PROXY_ALLOW_REUSE",
        "proxy_reuse_limit": "PLAN_CHECK_PROXY_REUSE_LIMIT",
        "countries": "PLAN_CHECK_COUNTRIES",
        "country_wait_timeout": "PLAN_CHECK_COUNTRY_WAIT_TIMEOUT",
        "payment_methods_enabled": "PLAN_CHECK_PAYMENT_METHODS_ENABLED",
        "auto_refresh_at_enabled": "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED",
        "legacy_route_source": "ACCOUNT_ACTION_PROXY_MODE",
        "registration_route_source": "REGISTRATION_PROXY_MODE",
    }


def _snapshot_value(snapshot, key: str, default=None):
    if isinstance(snapshot, dict) and key in snapshot:
        return snapshot[key]
    return default


def _captured_proxy_source(owner, purpose: str) -> str | None:
    """Resolve the effective route once, without persisting its URL/secret."""
    try:
        from core.proxy.account_routes import account_action_proxy_mode

        return str(account_action_proxy_mode(purpose) or "").strip() or None
    except Exception:
        owner.logger.exception("[Plan] 读取账号动作线路配置失败: purpose=%s", purpose)
        return None


def _country_proxy_source(snapshot) -> str:
    """历史快照只保留兼容值；新领取统一使用当前代理池来源。"""
    from core.proxy.account_routes import normalize_proxy_source

    values = snapshot.as_dict() if callable(getattr(snapshot, "as_dict", None)) else snapshot
    for key in ("ACCOUNT_PLAN_CHECK_PROXY_MODE", "ACCOUNT_ACTION_PROXY_MODE", "REGISTRATION_PROXY_MODE"):
        try:
            normalize_proxy_source(str((values or {}).get(key) or "registration"))
        except ValueError:
            # 旧快照可能带未来供应商 ID，不能因选路字段阻断重跑；供应商
            # 解析已迁移到池配置，目标国家和原预算仍由同一快照继续使用。
            continue
    return "pool"


def submission_snapshot(owner, trigger: str) -> tuple[bool, str | None, list[str] | None, dict]:
    """手动受理读取一次配置；注册后续把原读取入口交给仓储。"""
    snapshot_kwargs = {"config_snapshot_provider": owner.get_config_snapshot}
    registration_trigger = str(trigger).startswith("registration")
    if not registration_trigger:
        from config.countries import normalize_plan_check_countries
        snapshot = owner.get_config_snapshot()
        values = snapshot.as_dict() if callable(getattr(snapshot, "as_dict", None)) else snapshot
        countries = normalize_plan_check_countries(values.get("PLAN_CHECK_COUNTRIES", []))
        source = owner._country_proxy_source(snapshot)
        snapshot_kwargs = {"config_snapshot": snapshot}
    else:
        source = owner._captured_proxy_source("plan-check")
        countries = None
    return registration_trigger, source, countries, snapshot_kwargs
