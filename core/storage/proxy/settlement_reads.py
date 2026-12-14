"""结算期间对已初始化代理租约的读取。"""

from psycopg.rows import dict_row
from sqlalchemy import select

from core.storage import postgres, records
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session


def original_lease(lease_id: str, *, deadline: float | None = None) -> dict | None:
    """在调用方结算域中核对指定租约，沿用读取期限。"""
    model = record_model(records.PROXY_LEASES)
    with postgres.connect(row_factory=dict_row, deadline=deadline) as conn, orm_session(conn) as session:
        row = session.execute(select(model.lease_id, model.state).where(model.lease_id == lease_id)).mappings().first()
        return dict(row) if row is not None else None
