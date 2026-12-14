"""套餐受理的历史阶段领取接口，连接仅留在存储层。"""
from __future__ import annotations

from collections.abc import Sequence

STAGE_BUSY_REASON = "plan_check_busy"


def queued_changes(queued_at: str, *, retry: bool = False) -> dict:
    from core.storage.accounts.plan_claims import queued_changes as changes

    return changes(queued_at, retry=retry)


def claim_many(conn, account_ids: Sequence[int], *, queued_at: str, retry: bool = False) -> tuple[set[int], str, dict]:
    """沿用受理事务并返回实际占用的账号 ID。"""
    from core.storage.accounts import plan_claims

    return plan_claims.claim_many(account_ids, queued_at=queued_at, retry=retry, conn=conn), STAGE_BUSY_REASON, {}


def claim_retry_fallback(conn, account_id: int, *, queued_at: str) -> tuple[bool, dict]:
    from core.storage.accounts import plan_claims

    return plan_claims.claim_retry_fallback(account_id, queued_at=queued_at, conn=conn), {}


def restore_retry_marker(conn, account_id: int, *, queued_at: str, submitted_at: str) -> None:
    """历史单项兼容重跑以成功提交时刻记录套餐排队。"""
    from core.storage.accounts import plan_claims

    plan_claims.restore_retry_marker(account_id, submitted_at=submitted_at, conn=conn)


