"""套餐查询代理复用上限及其持久化计数。"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from core.storage import records as record_store

PROXY_LEASES = record_store.PROXY_LEASES


REUSE_LIMIT_DEFAULT = 3
REUSE_LIMIT_MIN = 1
REUSE_LIMIT_MAX = 100


class DuplicateProxyLeaseError(RuntimeError):
    """Another process already owns the endpoint or exit IP."""


class ProxyReuseLimitError(DuplicateProxyLeaseError):
    """套餐查询出口 IP 已达到持久化复用上限。"""

    def __init__(self, exit_ip: str, limit: int):
        self.exit_ip = str(exit_ip)
        self.limit = int(limit)
        super().__init__("当前线路已达到查询次数上限，等待其他可用线路")


def normalize_reuse_limit(value: int = REUSE_LIMIT_DEFAULT) -> int:
    """在存储边界校验有界的套餐查询复用次数。"""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("套餐查询复用次数必须是 1 到 100 的整数")
    if not REUSE_LIMIT_MIN <= value <= REUSE_LIMIT_MAX:
        raise ValueError("套餐查询复用次数必须在 1 到 100 之间")
    return value


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def plan_check_exit_ip_count(
    conn,
    exit_ip: str,
    *,
    now: str | None = None,
    exclude_lease_id: str | None = None,
) -> int:
    """统计当前事务中某出口 IP 的已交付及领取预留套餐查询租约。

    调用方必须先持有 ``proxy-exit-ip:<exit_ip>`` 锁。释放记录在原始过期前仍计数，
    pending 和确定未交付的记录不计数；旧记录缺少交付字段按已交付。
    """
    timestamp = now or _now()
    clauses = (
        '"purpose" = \'plan-check\'',
        '"exit_ip" = %s',
        '"expires_at" IS NOT NULL',
        '"expires_at" > %s',
        '"state" NOT IN (\'pending\', \'shared_pending\')',
        "COALESCE(data->>'delivery_state', 'delivered') <> 'not_delivered'",
    )
    params: list[Any] = [exit_ip, timestamp]
    if exclude_lease_id is not None:
        clauses += ('"lease_id" <> %s',)
        params.append(str(exclude_lease_id))
    return record_store.count_rows(PROXY_LEASES, where=" AND ".join(clauses), params=params, conn=conn)
