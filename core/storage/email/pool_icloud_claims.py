"""iCloud HME 领取、批次去重和未消费回退。"""
from __future__ import annotations

from typing import Any

from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage._common import _now
from core.storage.email.pool_lifecycle import _release_pool_email


def claim_next_icloud_hide_email(
    account_id: str | None = None,
    *,
    account_ids: list[str] | None = None,
    batch_id: str | None = None,
    job_id: int | None = None,
    email_source: str | None = None,
) -> dict | None:
    """原子领取 HME 邮箱，并在同一事务写入可选的批次去重记录。"""
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return None
    else:
        normalized_ids = None
    where = [
        "status = %s",
        "COALESCE(data->>'remote_active', 'true') <> 'false'",
        "COALESCE(data->>'email_invalid', 'false') <> 'true'",
    ]
    params: list[Any] = ["available"]
    if account_id:
        where.append("account_id = %s")
        params.append(str(account_id))
    if normalized_ids is not None:
        where.append("account_id = ANY(%s)")
        params.append(normalized_ids)
    normalized_batch = str(batch_id or "").strip()
    if normalized_batch:
        claims_table = postgres_store.qualified(
            record_store.REGISTRATION_BATCH_EMAIL_CLAIMS.name
        )
        jobs_table = postgres_store.qualified(record_store.JOBS.name)
        pool_name = postgres_store.quote_identifier(record_store.ICLOUD_HIDE_POOL.name)
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {claims_table} AS claimed "
            "WHERE claimed.batch_id = %s "
            f"AND lower(claimed.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
        # 兼容 registration_batch_email_claims 上线前已写入的批次任务。
        # 原子领取必须在选中池记录之前排除它们，不能依赖服务层二次登记。
        where.append(
            "NOT EXISTS ("
            f"SELECT 1 FROM {jobs_table} AS historical "
            "WHERE historical.batch_id = %s "
            f"AND lower(historical.email) = lower({pool_name}.email)"
            ")"
        )
        params.append(normalized_batch)
    changes = {"status": "used", "used_at": _now(), "note": None}
    if not normalized_batch:
        return record_store.claim_next_row(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=" AND ".join(where),
            params=params,
        )

    class _BatchClaimConflict(RuntimeError):
        pass

    # NOT EXISTS 与池行锁覆盖常规并发；极窄窗口内若另一事务的 claim 尚未
    # 可见，唯一键冲突会触发整笔回滚，再从下一个候选重新领取。
    from psycopg.errors import DeadlockDetected

    from core.storage.email import pool_repository

    for _attempt in range(8):
        try:
            with record_store.transaction() as conn:
                row = record_store.claim_next_row(
                    record_store.ICLOUD_HIDE_POOL,
                    changes=changes,
                    where=" AND ".join(where),
                    params=params,
                    conn=conn,
                )
                if row is None:
                    return None
                address = str(row.get("email") or "").strip().lower()
                claimed_at = _now()
                claim_key = f"{normalized_batch}\x1f{address}"
                inserted = record_store.insert_row_if_absent(
                    record_store.REGISTRATION_BATCH_EMAIL_CLAIMS,
                    "claim_key",
                    {
                        "claim_key": claim_key,
                        "batch_id": normalized_batch,
                        "email": address,
                        "job_id": int(job_id) if job_id is not None else None,
                        "email_source": str(email_source or "icloud_hide").strip()
                        or "icloud_hide",
                        "claimed_at": claimed_at,
                    },
                    conn=conn,
                )
                if inserted is None:
                    raise _BatchClaimConflict(claim_key)
                return row
        except _BatchClaimConflict:
            continue
        except DeadlockDetected:
            # This transaction only claims an available mailbox and writes its
            # idempotent batch claim. Retrying a PostgreSQL deadlock is safe;
            # never apply this policy to password/OTP or remote registration
            # requests whose result may already be irreversible.
            if _attempt >= 2:
                raise
            delay = 0.05 * (_attempt + 1)
            pool_repository.logger.warning(
                "iCloud HME 批次邮箱领取遇到 deadlock，准备重试 (%s/2)",
                _attempt + 1,
            )
            pool_repository.time.sleep(delay)
    raise RuntimeError("iCloud HME 批次邮箱并发领取冲突次数过多，请稍后重试")


def release_icloud_hide_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新 HME 别名的本地池状态；不会停用或删除 Apple 侧地址。"""
    extra = {"disabled_reason": "manual" if status == "disabled" else None}
    return _release_pool_email(record_store.ICLOUD_HIDE_POOL, email, status=status, note=note, extra=extra)


def release_unconsumed_icloud_hide_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 HME 别名。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.ICLOUD_HIDE_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                "AND COALESCE(data->>'remote_active', 'true') <> 'false' "
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)
