"""账号租约的领取、续期与释放。"""
from __future__ import annotations

import uuid
from datetime import timedelta
from typing import Any
from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage import records as record_store
from core.bulk_operations import execution as bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.operations.runtime import OperationAccountDeactivated
from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease


def _expired_without_permit():
    occupied = exists(select(Permit.permit_id).where(
        Permit.run_id == Lease.run_id, Permit.released_at.is_(None)))
    return (Lease.expires_at < func.now()) & ~occupied


def _cleanup_expired_leases(*, limit: int) -> int:
    """恢复时按到期顺序清理一批，跳过其他事务持有的租约。"""
    from core.storage.operations import permits

    with _common._connect() as conn:
        permits.admission_lock(conn)
        candidates = select(Lease.lease_token).where(_expired_without_permit()).order_by(
            Lease.expires_at, Lease.account_id, Lease.resource_family,
        ).limit(max(1, min(256, int(limit)))).with_for_update(skip_locked=True).cte("expired")
        return entities.change(conn, delete(Lease).where(
            Lease.lease_token.in_(select(candidates.c.lease_token)), _expired_without_permit(),
        ))


def heartbeat_run(run_id: int, lease_token: str = "", *, ttl_seconds: int = 600) -> bool:
    _schema.init_operation_schema()
    ttl = max(60, min(24 * 60 * 60, int(ttl_seconds or 600)))
    with _common._connect() as conn, bulk_execution.fact_update(bulk_fact_work(conn), int(run_id), emit=False):
        token = str(lease_token or "").strip()
        active = Run.status.in_(['running', 'cancelling', 'settling'])
        if token:
            live = exists(select(Lease.run_id).where(
                Lease.run_id == Run.id, Lease.lease_token == token, Lease.expires_at > func.now()))
            changed = entities.change(conn, update(Run).where(Run.id == int(run_id), active, live).values(
                heartbeat_at=func.now())) > 0
            if changed:
                changed = entities.change(conn, update(Lease).where(
                    Lease.run_id == int(run_id), Lease.lease_token == token, Lease.expires_at > func.now(),
                ).values(heartbeat_at=func.now(), expires_at=func.now() + timedelta(seconds=ttl))) > 0
            return changed
        return entities.change(conn, update(Run).where(
            Run.id == int(run_id), Run.account_id.is_(None), active,
        ).values(heartbeat_at=func.now())) > 0


def _acquire_account_lease(
    *, account_id: int, run_id: int, resource_family: str = "openai_interactive",
    ttl_seconds: int = 600,
) -> str | None:
    _schema.init_operation_schema()
    lease_token = uuid.uuid4().hex
    with _common._connect() as conn, conn.cursor() as cur:
        run = entities.first(conn, select(Run.status, Run.account_id, Run.resource_family, Run.data).where(
            Run.id == int(run_id)).with_for_update())
        if not run or str(run.get("status") or "") not in {"running", "cancelling", "settling"}:
            return None
        if int(run.get("account_id") or 0) != int(account_id):
            return None
        family = str(run.get("resource_family") or "openai_interactive")
        data = _common._decode(run.get("data")) or {}
        completion_lease = (
            family == "registration_completion" and resource_family == "openai_interactive"
            and data.get("registration_completion") is True and data.get("steps") == ["password"]
        )
        if family != str(resource_family) and not completion_lease:
            return None
        account = (
            _common._settlement_account(cur, int(account_id), for_update=True)
            if _common.current_settlement_domain() is not None
            else record_store.get_row(record_store.ACCOUNTS, int(account_id), conn=conn, for_update=True)
        )
        if _common._account_is_deactivated(account):
            raise OperationAccountDeactivated("账号已确认停用，禁止申请任务 lease")
        entities.change(conn, delete(Lease).where(
            Lease.account_id == int(account_id), Lease.resource_family == str(resource_family),
            _expired_without_permit(),
        ))
        row = entities.first(conn, insert(Lease).values(
            account_id=int(account_id), resource_family=str(resource_family), run_id=int(run_id),
            lease_token=lease_token, expires_at=func.now() + timedelta(seconds=max(60, int(ttl_seconds))),
        ).on_conflict_do_nothing(index_elements=[Lease.account_id, Lease.resource_family]).returning(Lease.lease_token))
        return str(row["lease_token"]) if row else None


def release_account_lease(run_id: int, lease_token: str = "") -> bool:
    _schema.init_operation_schema()
    with _common._connect() as conn:
        statement = delete(Lease).where(Lease.run_id == int(run_id))
        if lease_token:
            statement = statement.where(Lease.lease_token == str(lease_token))
        return entities.change(conn, statement) > 0


def acquire_account_lease(account_id: int, run_id: int, **kwargs: Any) -> str | None:
    return _acquire_account_lease(account_id=account_id, run_id=run_id, **kwargs)
