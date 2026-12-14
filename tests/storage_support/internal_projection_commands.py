"""固定批次投影、重试收口与租约清理命令；不接收 SQL、表或连接。"""
from core.storage.operations import projection, recovery
from core.storage.proxy import leases
from tests.storage_support.isolation import require_isolated


def project_claimed_batch(batch):
    require_isolated()
    return projection._project_claimed_batch(batch)


def complete_projection(batch, queue_id):
    require_isolated()
    return projection._complete_projection(batch, queue_id)


def cleanup_expired_proxy_leases():
    require_isolated()
    return leases._cleanup_expired()


def reset_recovery_cursor(domain_id):
    require_isolated()
    recovery._SETTLEMENT_RECOVERY_CURSOR.pop(domain_id, None)


def drain_projection_queue(*, limit):
    require_isolated()
    return projection.drain_projection_queue(limit=limit)
