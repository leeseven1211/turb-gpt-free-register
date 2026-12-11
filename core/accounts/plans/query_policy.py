"""套餐查询限速、支付预检和注册复查配置。"""
from __future__ import annotations


def _int_setting(owner, name: str, default: int, lower: int, upper: int) -> int:
    try:
        value = int(getattr(owner.proxy_cfg, name, default) or default)
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


def _float_setting(owner, name: str, default: float, lower: float, upper: float) -> float:
    try:
        value = float(getattr(owner.proxy_cfg, name, default) or 0.0)
    except (TypeError, ValueError):
        value = default
    return max(lower, min(upper, value))


def _payment_methods_enabled(owner, config_snapshot: dict | None = None) -> bool:
    """支付预检遵循入队快照，兼容缺少该字段的历史任务。"""
    return bool(owner._snapshot_value(
        config_snapshot, "payment_methods_enabled",
        getattr(owner.proxy_cfg, "PLAN_CHECK_PAYMENT_METHODS_ENABLED", False),
    ))


def _wait_for_rate_slot(
    owner, config_snapshot: dict | None = None, *, deadline_at: float | None = None, operation_context=None,
) -> None:
    """为所有查询线程分配错开的请求启动时间。"""
    min_interval = owner._float_setting(
        "PLAN_CHECK_MIN_INTERVAL", 0.4, 0.0, 30.0,
    ) if config_snapshot is None else max(
        0.0,
        min(30.0, float(owner._snapshot_value(config_snapshot, "min_interval", 0.4) or 0.0)),
    )
    jitter = owner._float_setting(
        "PLAN_CHECK_JITTER", 0.3, 0.0, 30.0,
    ) if config_snapshot is None else max(
        0.0,
        min(30.0, float(owner._snapshot_value(config_snapshot, "jitter", 0.3) or 0.0)),
    )
    with owner._RATE_LOCK:
        now = owner.time.monotonic()
        scheduled = max(now, owner._NEXT_REQUEST_AT) + (owner.random.uniform(0.0, jitter) if jitter else 0.0)
        owner._NEXT_REQUEST_AT = scheduled + min_interval
    wait_seconds = scheduled - now
    if deadline_at is None:
        if wait_seconds > 0:
            owner.time.sleep(wait_seconds)
        return
    while True:
        owner._checkpoint(operation_context, "套餐限速等待时检查取消状态")
        remaining = deadline_at - owner.time.time()
        if remaining <= 0:
            raise TimeoutError("国家查询总期限已到")
        wait_seconds = scheduled - owner.time.monotonic()
        if wait_seconds <= 0:
            return
        owner.time.sleep(min(.25, wait_seconds, remaining))


def _registration_recheck_delay(owner, config_snapshot: dict | None = None) -> float:
    if config_snapshot is None:
        return owner._float_setting("PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 2.0, 0.0, 30.0)
    try:
        value = float(owner._snapshot_value(config_snapshot, "registration_recheck_delay", 2.0) or 0.0)
    except (TypeError, ValueError):
        value = 2.0
    return max(0.0, min(30.0, value))


def queue_settings() -> dict:
    from core.accounts.plans import service

    return {
        "workers": service.configured_workers(),
        "registration_workers": service._WORKERS,
        "queue_limit": service._QUEUE_LIMIT,
        "min_interval": service._float_setting("PLAN_CHECK_MIN_INTERVAL", 0.4, 0.0, 30.0),
        "jitter": service._float_setting("PLAN_CHECK_JITTER", 0.3, 0.0, 30.0),
    }
