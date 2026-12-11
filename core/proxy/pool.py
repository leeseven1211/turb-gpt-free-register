"""统一代理池：后台准备可用库存，任务仅领取和释放租约。"""
from __future__ import annotations

import atexit
from dataclasses import dataclass, field
import logging
import threading
import time

from core.storage.proxy import pool as store, leases as proxy_lease_store
from core.proxy.pool_allocation import acquire
from core.proxy.pool_config import (
    _normalize_country, _normalize_pool_source, _profile_key, _provider_options,
    _static_claim_scope, _validate_lifetime, default_country, pool_source, settings,
)
from core.proxy.pool_status import snapshot, worker_status
from core.proxy.sources import get_source, is_supply_source

logger = logging.getLogger('core.proxy_pool')
_lock = threading.RLock()
_stop = threading.Event()
_profiles: dict[str, "Profile"] = {}
_maintenance_turn = 0
_global_maintenance_lock = threading.Lock()
_global_maintenance_due = 0.0


class ProxyPoolTimeout(TimeoutError):
    """在领取期限内没有符合用途和寿命要求的可用代理。"""
    code = "proxy_pool_wait_timeout"


class ProxyPoolConfigurationError(ValueError):
    """供给配置不可能满足库存准入条件，禁止反复向供应商提取。"""
    code = "proxy_pool_invalid_lifetime"


@dataclass
class Profile:
    key: str
    provider: str
    options: dict
    waiting: int = 0
    touched: float = field(default_factory=time.monotonic)
    failures: int = 0
    retry_after: float = 0
    last_served: int = 0
    last_supply_error: str | None = None
    last_supply_error_class: str | None = None


def _profile(provider: str, options: dict) -> Profile:
    key = _profile_key(provider, options)
    with _lock:
        profile = _profiles.setdefault(key, Profile(key, provider, dict(options)))
        profile.touched = time.monotonic()
        return profile


def _pool_countries() -> list[str]:
    """合并默认国家与预热国家，保持配置顺序并去重。"""
    from config import proxy as cfg
    from config.countries import normalize_plan_check_countries, normalize_proxy_pool_countries

    values: list[str] = []
    default = default_country()
    if default:
        values.append(default)
    values.extend(normalize_proxy_pool_countries(getattr(cfg, "PROXY_POOL_COUNTRIES", [])))
    # 套餐多国是业务目标国家，不是供应商选择；当前池应提前准备这些
    # 国家，避免某个动作配置决定是否建立库存 profile。
    values.extend(normalize_plan_check_countries(getattr(cfg, "PLAN_CHECK_COUNTRIES", [])))
    return list(dict.fromkeys(str(value).strip().upper() for value in values if str(value).strip()))


def _configured_profile_options() -> list[tuple[str, dict]]:
    """按当前统一池来源与目标国家建立 profile，不读取业务供应商配置。"""
    from config import proxy as cfg
    source = pool_source()
    countries = _pool_countries()
    profiles: dict[str, tuple[str, dict]] = {}

    def add(provider: str, options: dict) -> None:
        profiles[_profile_key(provider, options)] = (provider, options)

    if is_supply_source(source):
        options = _provider_options(source, region=default_country() or None)
        if str(options["api_url"] or "").strip():
            add(source, options)
            for country in countries:
                add(source, _provider_options(source, region=country))
    if source == "manual" and list(getattr(cfg, "PROXY_POOL", []) or []):
        urls = list(getattr(cfg, "PROXY_POOL", []) or [])
        add("proxy_pool", {"urls": urls})
        for country in countries:
            add("proxy_pool", {"urls": urls, "region": country})
    return list(profiles.values())


def _public_source_profile(country: str | None) -> tuple[str, dict, dict]:
    """解析一次当前池来源；每次等待轮次都会重新调用以支持热切换。"""
    from config import proxy as cfg

    source = pool_source()
    selected = _normalize_country(country)
    if is_supply_source(source):
        options = _provider_options(source, region=selected or None)
        if not str(options["api_url"] or "").strip():
            raise ValueError(f"代理池缺少 {get_source(source).label} 提取配置")
        return source, options, {}
    urls = list(getattr(cfg, "PROXY_POOL", []) or [])
    if not urls:
        raise ValueError("统一代理池未配置手动代理地址")
    options = {"urls": urls}
    if selected:
        options["region"] = selected
    return "proxy_pool", options, _static_claim_scope(options)


def _profile_is_current(profile: Profile, configured_keys: set[str] | None = None) -> bool:
    """核对当前来源与连接配置；真实等待国家无需出现在预热名单中。"""
    if configured_keys and profile.key in configured_keys:
        return True
    try:
        from config import proxy as cfg

        source = pool_source()
        if is_supply_source(source):
            if profile.provider != source:
                return False
            options = _provider_options(source, region=None)
            if not str(options["api_url"] or "").strip():
                return False
            if any(profile.options.get(key) != options.get(key)
                   for key in ("api_url", "protocol", "session_minutes")):
                return False
            _normalize_country(profile.options.get("region"))
            return True
        urls = [str(url).strip() for url in list(getattr(cfg, "PROXY_POOL", []) or []) if str(url).strip()]
        if profile.provider != "proxy_pool" or not urls:
            return False
        profile_urls = [str(url).strip() for url in profile.options.get("urls", []) if str(url).strip()]
        if profile_urls != urls:
            return False
        _normalize_country(profile.options.get("region"))
        return True
    except (ValueError, TypeError, KeyError):
        return False


def start(*, prewarm: bool = False) -> None:
    """显式启动或按首次申请启动；重启先收口失效库存，不复活任务租约。"""
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return
    from core.proxy import pool_v2

    pool_v2.start(prewarm=prewarm)


def stop(timeout: float = 3.0) -> bool:
    _stop.set()
    try:
        from core.proxy import pool_v2

        return pool_v2.stop(timeout=timeout)
    except Exception:
        logger.debug("代理池 v2 停止失败", exc_info=True)
        return False


atexit.register(stop)


def acquire_proxy(
    *,
    purpose: str = "registration",
    country: str | None = None,
    region: str | None = None,
    timeout: float | None = None,
    budget: float | None = None,
    progress_callback=None,
    cancel=None,
    account_id: int | None = None,
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
    correlation_id: str | int | None = None,
    job_id: str | int | None = None,
    allow_reuse: bool = False,
    reuse_limit: int | None = None,
    excluded_exit_ip: str | None = None,
    excluded_exit_ips: tuple[str, ...] | list[str] | set[str] | None = None,
):
    """统一业务领取入口。

    业务只提交用途、国家、领取预算和关联 ID；当前代理平台或手动来源由
    池配置决定。``provider``、供应商 API 和手工 URL 仅在本模块内部传给
    底层适配器，避免注册、账号动作和套餐查询重新绕过池。
    """
    selected_region = _normalize_country(country or region) or default_country() or None
    correlation = job_id if job_id is not None else correlation_id
    selected_timeout = timeout if timeout is not None else budget
    common = {
        "purpose": purpose,
        "region": selected_region,
        "timeout": selected_timeout,
        "progress_callback": progress_callback,
        "cancel": cancel,
        "account_id": account_id,
        "operation_task_id": operation_task_id,
        "operation_run_id": operation_run_id,
        "registration_job_id": registration_job_id,
        "route_attempt_no": route_attempt_no,
        "allow_reuse": allow_reuse,
        "reuse_limit": reuse_limit,
        "excluded_exit_ip": excluded_exit_ip,
        "excluded_exit_ips": excluded_exit_ips,
    }
    if correlation is not None:
        common["job_id"] = correlation
    common = {key: value for key, value in common.items() if value is not None}
    provider, options, claim_scope = _public_source_profile(selected_region)
    return acquire(
        provider=provider,
        static_urls=options.get("urls"),
        _source_resolver=lambda: _public_source_profile(selected_region),
        _claim_scope=claim_scope,
        **common,
    )


def _forget_anchor(lease_id: str) -> None:
    from core.proxy import provider as provider
    with provider._STATE_LOCK:
        for endpoint, lease in list(provider._ACTIVE_ENDPOINTS.items()):
            if lease.lease_id == lease_id:
                provider._ACTIVE_ENDPOINTS.pop(endpoint, None)


def release(lease, *, reason: str, fault: bool = False) -> None:
    cooldown = max(0, get_source(lease.provider).settings()["recent_ttl"]) if is_supply_source(lease.provider) else 0
    store.release(lease, reason=reason, fault=fault, cooldown=cooldown)
    lease.state = "released"
    if not lease.metadata.get("allow_reuse") or fault:
        _forget_anchor(lease.metadata["pool_anchor_id"])
