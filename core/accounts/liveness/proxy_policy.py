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


def acquire_account_proxy_with_retries(
    entry: ModuleType, *,
    acquire_proxy,
    account_id: int,
    email: str,
    purpose: str,
    rotation_index: int = 0,
    retry_callback=None,
    config_snapshot: dict | None = None,
    source: str | None = None,
    region: str | None = None,
    timeout: float | None = None,
):
    """只重试账号动作的代理申请，不重跑后续认证步骤。"""
    retry_limit = entry._account_action_proxy_retry_limit(config_snapshot)
    base_rotation = max(0, int(rotation_index or 0))
    deadline = None if timeout is None else entry.time.monotonic() + max(0, float(timeout))
    for attempt in range(retry_limit + 1):
        remaining = None if deadline is None else deadline - entry.time.monotonic()
        if remaining is not None and remaining <= 0:
            from core.network.at_transport_recovery import AtRecoveryTimeout

            raise AtRecoveryTimeout("AT 刷新等待代理时网络恢复总预算耗尽")
        try:
            return acquire_proxy(
                account_id=account_id,
                email=email,
                purpose=purpose,
                rotation_index=base_rotation + attempt,
                **({"source": source} if source else {}),
                **({"region": region} if region else {}),
                **({"timeout": remaining} if remaining is not None else {}),
            )
        except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
            raise
        except Exception as exc:
            if attempt >= retry_limit or not entry._is_retryable_account_proxy_acquisition_error(exc):
                raise
            next_attempt = attempt + 1
            if retry_callback is not None:
                retry_callback(next_attempt, retry_limit, exc)
            delay = entry._account_action_proxy_retry_delay(config_snapshot)
            if delay:
                entry.time.sleep(delay if deadline is None else min(delay, max(0, deadline - entry.time.monotonic())))
