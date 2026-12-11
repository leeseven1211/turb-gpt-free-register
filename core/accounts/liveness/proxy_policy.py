"""查活代理申请策略和刷新 AT 网络恢复参数。"""
from __future__ import annotations

from types import ModuleType


def _token_probe_retryable(result: dict) -> bool:
    """只有网络/风控类结果才值得换线路；查活不会因 Token 失效自动重登录。"""
    if result.get("needs_live_check") or result.get("token_expired") is True:
        return False
    status = result.get("http_status")
    if status is None:
        return True
    try:
        status = int(status)
    except (TypeError, ValueError):
        return False
    return status in {403, 408, 409, 425, 429} or status >= 500


def _account_action_proxy_retry_limit(entry: ModuleType, config_snapshot: dict | None = None) -> int:
    """读取账号动作代理申请的额外换线次数。"""
    if config_snapshot is not None:
        try:
            value = int(entry._snapshot_value(config_snapshot, "proxy_retry_limit", 2) or 0)
        except (TypeError, ValueError):
            value = 2
        return max(0, min(3, value))
    try:
        from config import proxy as proxy_config

        value = int(getattr(proxy_config, "ACCOUNT_ACTION_PROXY_RETRIES", 2) or 0)
    except (TypeError, ValueError, ImportError):
        value = 2
    return max(0, min(3, value))


def _account_action_proxy_retry_delay(entry: ModuleType, config_snapshot: dict | None = None) -> float:
    if config_snapshot is not None:
        try:
            value = float(entry._snapshot_value(config_snapshot, "proxy_retry_delay", 1.0) or 0.0)
        except (TypeError, ValueError):
            value = 1.0
        return max(0.0, min(10.0, value))
    try:
        from config import proxy as proxy_config

        value = float(getattr(proxy_config, "ACCOUNT_ACTION_PROXY_RETRY_DELAY", 1.0) or 0)
    except (TypeError, ValueError, ImportError):
        value = 1.0
    return max(0.0, min(10.0, value))


def _at_network_recovery_policy(config_snapshot: dict | None) -> tuple[int, float]:
    """冻结本 Run 的额外换线次数和网络恢复总预算。"""
    from config import account as account_config

    def number(key, attribute, default):
        raw = config_snapshot.get(key, default) if isinstance(config_snapshot, dict) else getattr(account_config, attribute, default)
        try:
            return int(raw)
        except (TypeError, ValueError, OverflowError):
            return default

    retries = number("network_retry_limit", "ACCOUNT_AT_REFRESH_NETWORK_RETRIES", 2)
    seconds = number("network_timeout_seconds", "ACCOUNT_AT_REFRESH_NETWORK_TIMEOUT_SECONDS", 900)
    return max(0, min(5, retries)), float(max(60, min(3600, seconds)))


def _is_retryable_account_proxy_acquisition_error(error: object) -> bool:
    """只把代理平台/租约碰撞视为可换线错误。"""
    text = str(error or "").lower()
    return any(marker in text for marker in (
        "duplicateproxyerror",
        "1024proxy 获取失败",
        "1024proxy 批量获取失败",
    ))
