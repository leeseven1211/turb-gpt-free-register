"""代理池容量配置、供应商解析与静态库存范围。"""
from __future__ import annotations

import hashlib
import json

from core.proxy.sources import get_source, is_supply_source


def _normalize_country(value: str | None, *, allow_empty: bool = True) -> str:
    """只接受 ISO 3166-1 alpha-2 国家码，拒绝 Rand/未知两位码。"""
    from config.countries import ISO_3166_ALPHA2

    country = str(value or "").strip().upper()
    if not country and allow_empty:
        return ""
    if country == "RAND" or country not in ISO_3166_ALPHA2:
        raise ValueError(f"代理池国家必须是已知 ISO 3166-1 两位代码：{value}")
    return country


def settings() -> dict:
    from config import proxy as cfg
    maximum = max(1, int(cfg.PROXY_POOL_MAX_SIZE))
    minimum = max(0, int(cfg.PROXY_POOL_MIN_READY))
    if minimum > maximum:
        raise ValueError("代理池最小可用数量不能超过最大容量")
    return {"min_ready": minimum, "max_size": maximum,
            "wait_timeout": float(cfg.PROXY_POOL_WAIT_TIMEOUT), "min_ttl": float(cfg.PROXY_POOL_MIN_TTL),
            "max_idle": float(cfg.PROXY_POOL_MAX_IDLE),
            "workers": int(cfg.PROXY_POOL_WORKERS)}


def _profile_key(provider: str, options: dict) -> str:
    """根据完整供应商参数生成 profile 键，保留同地区不同配置的历史 profile。"""
    return hashlib.sha256(json.dumps([provider, options], sort_keys=True).encode()).hexdigest()


def _provider_options(source: str = "1024proxy", **kwargs) -> dict:
    return get_source(source).options(**kwargs)


def _normalize_pool_source(value: str | None) -> str:
    """将池来源配置归一为当前池内适配器名称。

    业务调用方不应选择供应商；旧配置值只用于迁移，不会让新领取绕过统一池。
    """
    raw = str(value or "").strip().lower()
    aliases = {
        "1024": "1024proxy",
        "1024proxy": "1024proxy",
        "provider": "1024proxy",
        "provider:1024proxy": "1024proxy",
        "711": "711proxy",
        "711proxy": "711proxy",
        "pool": "manual",
        "static_pool": "manual",
        "proxy_pool": "manual",
        "manual": "manual",
    }
    return aliases.get(raw, "manual" if raw in {"direct", "none"} else raw or "manual")


def pool_source() -> str:
    """返回当前统一代理池来源，不读取任何业务动作的供应商选择。

    新配置不存在时兼容旧 ``REGISTRATION_PROXY_MODE`` 与静态池。即使旧值
    是 direct/none，也不会为新业务请求创建直连线路。
    """
    from config import proxy as cfg

    configured = getattr(cfg, "PROXY_POOL_SOURCE", None)
    if str(configured or "").strip():
        source = _normalize_pool_source(configured)
    else:
        legacy = str(getattr(cfg, "REGISTRATION_PROXY_MODE", "") or "").strip().lower()
        if legacy in {"1024", "1024proxy", "provider"}:
            source = "1024proxy"
        elif legacy in {"pool", "static_pool", "proxy_pool"}:
            source = "manual"
        else:
            # 旧 direct/none 只代表历史快照，不应偷偷回退静态池或直连；
            # 统一池的默认来源仍是 1024Proxy，缺配置时明确报错。
            source = "1024proxy"
    if source != "manual" and not is_supply_source(source):
        raise ValueError(f"不支持的代理池来源: {source!r}")
    return source


def default_country() -> str:
    """返回无目标国家领取时使用的池默认国家。"""
    from config import proxy as cfg
    from core.proxy import pool

    raw = getattr(cfg, "PROXY_POOL_DEFAULT_COUNTRY", None)
    if not str(raw or "").strip() and pool.pool_source() == "1024proxy":
        raw = getattr(cfg, "PROXY_1024_REGION", "")
    return _normalize_country(raw)


def _static_claim_scope(options: dict) -> dict:
    """同一静态来源的国家库存共享端点，不依赖进程内 profile 已恢复。"""
    from config.countries import ISO_3166_ALPHA2
    from core.proxy import pool

    urls = list(options["urls"])
    # 从同一完整来源稳定推导所有国家键，重启或移除预热国家后仍可领取旧库存。
    keys = [pool._profile_key("proxy_pool", {"urls": urls})]
    keys.extend(pool._profile_key("proxy_pool", {"urls": urls, "region": country})
                for country in sorted(ISO_3166_ALPHA2))
    return {"profile_keys": keys, "source_urls": [str(url).strip() for url in urls],
            "required_region": str(options.get("region") or "").strip().upper() or None}


def _validate_lifetime(provider: str, options: dict, policy: dict) -> None:
    from core.proxy.pool import ProxyPoolConfigurationError

    if is_supply_source(provider):
        source = get_source(provider)
        lifetime = max(1, min(source.max_session_minutes, int(options["session_minutes"]))) * 60
        if lifetime <= policy["min_ttl"]:
            raise ProxyPoolConfigurationError(f"{source.label} 会话时长必须大于代理池最短剩余寿命，并为出口检测预留时间")
