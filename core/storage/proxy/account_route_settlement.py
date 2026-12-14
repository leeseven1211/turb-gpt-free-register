"""账号代理租约的原始行读回和释放补写。"""
from __future__ import annotations

from psycopg.rows import dict_row
from sqlalchemy import select, update, func

from core.storage import postgres, records
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session


def read_original(lease_id: str | None, *, deadline=None) -> dict | None:
    """使用结算域中的独立连接读回原租约行。"""
    with postgres.connect(row_factory=dict_row, deadline=deadline) as conn:
        model = record_model(records.PROXY_LEASES)
        with orm_session(conn) as session:
            row = session.scalar(select(model).where(model.lease_id == lease_id))
            return entity_row(records.PROXY_LEASES, row) if row is not None else None


def retry_original_release(lease_id: str, *, recent_until, reason, deadline=None) -> None:
    """只补写原租约的释放，保留冷却期限和已终态的记录。"""
    with postgres.connect(deadline=deadline) as conn:
        model = record_model(records.PROXY_LEASES)
        statement = update(model).where(model.lease_id == lease_id,
            model.state.in_(('leased', 'shared_leased', 'pool_leased', 'recent'))).values(
                state='recent' if recent_until else 'released', recent_until=recent_until,
                released_at=func.now(), release_reason=str(reason or 'account-route-release')[:120],
            ).execution_options(synchronize_session=False)
        with orm_session(conn) as session:
            session.execute(statement)
        conn.commit()
