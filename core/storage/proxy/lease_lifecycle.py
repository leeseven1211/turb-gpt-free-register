"""代理租约的预留、激活、释放与过期。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import and_, delete, or_, select

from core.storage import records as record_store
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session
from core.storage.proxy.lease_correlation import _optional_int
from core.storage.proxy.lease_facets import _invalidate_summary_caches
from core.storage.proxy.lease_reuse import (
    REUSE_LIMIT_DEFAULT,
    DuplicateProxyLeaseError,
    ProxyReuseLimitError,
    _now,
    normalize_reuse_limit,
    plan_check_exit_ip_count,
)

PROXY_LEASES = record_store.PROXY_LEASES
ACTIVE_STATES = ("pending", "leased", "recent", "shared_pending", "shared_leased", "pool_leased")


def _occupied(conn, *, endpoint=None, exit_ip=None, exclude_id=None):
    """调用方持有端点或出口锁，合并检查独占索引覆盖行和未到期的共享租约。"""
    lease = record_model(PROXY_LEASES)
    if endpoint is not None:
        condition = and_(lease.endpoint == endpoint, lease.endpoint_owner.is_(True))
        exclusive = ("pending", "leased", "recent")
        shared = ("shared_pending", "shared_leased", "pool_leased")
    else:
        condition = and_(lease.exit_ip == exit_ip, lease.id != exclude_id)
        exclusive = ("leased", "recent")
        shared = ("shared_leased", "pool_leased")
    # 独占状态按部分唯一索引的实际条件判断，到期但未清理时仍占位。
    statement = select(lease.id).where(condition, or_(
        lease.state.in_(exclusive),
        and_(lease.state.in_(shared), or_(lease.expires_at.is_(None), lease.expires_at > _now())),
    )).limit(1)
    with orm_session(conn) as session:
        return session.scalar(statement) is not None


def _cleanup_expired() -> None:
    now = _now()
    record_store.init()
    with record_store.transaction() as conn:
        expired_active = record_store.patch_rows_where(
            PROXY_LEASES,
            changes={"state": "released", "released_at": now},
            where='"state" IN (\'pending\', \'leased\', \'shared_pending\', \'shared_leased\', \'pool_leased\') AND "expires_at" IS NOT NULL AND "expires_at" <= %s',
            params=(now,),
            conn=conn,
        )
        expired_recent = record_store.patch_rows_where(
            PROXY_LEASES,
            changes={"state": "released"},
            where='"state" = \'recent\' AND "recent_until" IS NOT NULL AND "recent_until" <= %s',
            params=(now,),
            conn=conn,
        )
    if expired_active or expired_recent:
        _invalidate_summary_caches()


def reserve_pending(
    *,
    lease_id: str,
    provider: str,
    endpoint: str,
    proxy_url: str,
    acquired_at: str,
    expires_at: str,
    batch_id: str | None = None,
    job_id: int | str | None = None,
    account_id: int | None = None,
    purpose: str | None = None,
    operation_task_id: int | None = None,
    operation_run_id: int | None = None,
    registration_job_id: int | None = None,
    route_attempt_no: int | None = None,
    allow_reuse: bool = False,
) -> None:
    """Reserve an endpoint before network validation.

    The partial endpoint index makes this operation mutually exclusive across
    WebUI/CLI processes. A duplicate is reported separately from database errors
    so the provider can fetch another endpoint.
    """
    if allow_reuse and purpose != "plan-check":
        raise ValueError("仅套餐查询允许建立共享代理租约")
    _cleanup_expired()
    try:
        with record_store.transaction() as conn:
            # 两类租约按端点串行检查和创建；严格模式不能绕过已活跃的共享查询。
            record_store.advisory_xact_lock(conn, f"proxy-endpoint:{endpoint}")
            if not allow_reuse and _occupied(conn, endpoint=endpoint):
                raise DuplicateProxyLeaseError(f"端点已被其他进程占用: {endpoint}")
            record_store.insert_row(
                PROXY_LEASES,
                {
                    "lease_id": lease_id,
                    "provider": provider,
                    "endpoint": endpoint,
                    "proxy_url": proxy_url,
                    # 共享状态不进入端点/出口 IP 独占索引，但每个查询仍有独立租约。
                    "state": "shared_pending" if allow_reuse else "pending",
                    "allow_reuse": bool(allow_reuse),
                    "acquired_at": acquired_at,
                    "expires_at": expires_at,
                    "batch_id": batch_id,
                    "job_id": str(job_id) if job_id is not None else None,
                    "account_id": _optional_int(account_id),
                    "purpose": str(purpose or "").strip()[:80] or None,
                    "operation_task_id": _optional_int(operation_task_id),
                    "operation_run_id": _optional_int(operation_run_id),
                    "registration_job_id": _optional_int(registration_job_id),
                    "route_attempt_no": _optional_int(route_attempt_no),
                },
                conn=conn,
            )
    except Exception as exc:
        text = str(exc).lower()
        if "duplicate key" in text or "unique constraint" in text or "unique index" in text:
            raise DuplicateProxyLeaseError(f"端点已被其他进程占用: {endpoint}") from exc
        raise
    _invalidate_summary_caches()


def activate(
    *,
    lease_id: str,
    exit_ip: str | None,
    region: str | None,
    expires_at: str,
    reuse_limit: int = REUSE_LIMIT_DEFAULT,
) -> None:
    """Promote a pending lease after exit validation."""
    try:
        with record_store.transaction() as conn:
            row = record_store.get_row_by(
                PROXY_LEASES, "lease_id", str(lease_id), conn=conn, for_update=True,
            )
            if row is None:
                raise RuntimeError(f"代理租约不存在: {lease_id}")
            now = _now()
            shared = bool(row.get("allow_reuse"))
            if shared and row.get("purpose") != "plan-check":
                raise ValueError("仅套餐查询允许建立共享代理租约")
            if shared:
                if not exit_ip:
                    raise ValueError("共享代理租约必须确认实际出口 IP")
                limit = normalize_reuse_limit(reuse_limit)
            elif exit_ip:
                # 严格租约保留原有行为；reuse_limit 只对共享套餐查询生效。
                limit = None
            else:
                limit = None
            if exit_ip:
                record_store.advisory_xact_lock(conn, f"proxy-exit-ip:{exit_ip}")
            if (
                row.get("state") not in {"pending", "leased", "shared_pending", "shared_leased"}
                or (row.get("expires_at") and str(row["expires_at"]) <= now)
            ):
                raise RuntimeError(f"代理租约已结束，不能恢复为使用中: {lease_id}")
            if row.get("state") in {"leased", "shared_leased"}:
                if str(row.get("exit_ip") or "") != str(exit_ip or ""):
                    raise RuntimeError(f"代理租约已经绑定其他出口 IP，不能改写: {lease_id}")
                return
            if exit_ip:
                # 出口尚未被唯一索引保护的共享租约也参与严格模式的重复检查。
                if shared and plan_check_exit_ip_count(conn, exit_ip, now=now) >= int(limit):
                    raise ProxyReuseLimitError(exit_ip, int(limit))
                if not shared and _occupied(conn, exit_ip=exit_ip, exclude_id=int(row["id"])):
                    raise DuplicateProxyLeaseError(f"出口 IP 已被其他进程占用: {exit_ip}")
            if not record_store.patch_row(
                PROXY_LEASES,
                int(row["id"]),
                {
                    "state": "shared_leased" if row.get("allow_reuse") else "leased",
                    "exit_ip": exit_ip,
                    "region": region,
                    "expires_at": expires_at,
                },
                conn=conn,
            ):
                raise RuntimeError(f"代理租约不存在或已失效: {lease_id}")
    except Exception as exc:
        text = str(exc).lower()
        if "duplicate key" in text or "unique constraint" in text or "unique index" in text:
            raise DuplicateProxyLeaseError(f"出口 IP 已被其他进程占用: {exit_ip or '-'}") from exc
        raise
    _invalidate_summary_caches()


def release(
    *,
    lease_id: str,
    recent_until: str | None,
    reason: str,
) -> None:
    with record_store.transaction() as conn:
        row = record_store.get_row_by(
            PROXY_LEASES, "lease_id", str(lease_id), conn=conn, for_update=True,
        )
        if row is None or row.get("state") not in ACTIVE_STATES:
            return
        now = _now()
        expired_at = row.get("recent_until") if row.get("state") == "recent" else row.get("expires_at")
        if row.get("allow_reuse") or (expired_at and str(expired_at) <= now):
            # 共享查询没有独占冷却期；已过期租约不能因迟到的释放再次占用线路。
            recent_until = None
        changes: dict[str, Any] = {
            "state": "recent" if recent_until else "released",
            "recent_until": recent_until,
            "released_at": now,
            "release_reason": str(reason or "completed")[:120],
        }
        record_store.patch_row(PROXY_LEASES, int(row["id"]), changes, conn=conn)
    _invalidate_summary_caches()


def abort(lease_id: str) -> None:
    """Remove a validation reservation after a failed candidate."""
    record_store.init()
    lease = record_model(PROXY_LEASES)
    with record_store.transaction() as conn, orm_session(conn) as session:
        removed = session.scalar(delete(lease).where(lease.lease_id == str(lease_id)).returning(lease.id))
    if removed is not None:
        _invalidate_summary_caches()


def active_rows() -> list[dict]:
    return record_store.list_rows(
        PROXY_LEASES,
        where='"state" IN (\'pending\', \'leased\', \'recent\', \'shared_pending\', \'shared_leased\', \'pool_leased\')',
        order_by='"id" DESC',
    )
