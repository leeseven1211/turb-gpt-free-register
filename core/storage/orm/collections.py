"""兼容集合的实体读写，不管理缓存或建表。"""
import json

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.runtime_entities import AppCollection
from core.storage.orm.session import orm_read_session, orm_session


def load(connection, name):
    with orm_read_session(connection) as session:
        row = session.execute(select(AppCollection.payload).where(AppCollection.name == name)).first()
        return (False, None) if row is None else (True, row[0])


def save(connection, name, serialized):
    # 沿用调用方已经完成的 JSON 编码校验，包括非 ASCII 和 JSON null。
    statement = insert(AppCollection).values(name=name, payload=json.loads(serialized), updated_at=func.now())
    statement = statement.on_conflict_do_update(index_elements=[AppCollection.name], set_={
        'payload': statement.excluded.payload, 'updated_at': func.now(),
    })
    with orm_session(connection) as session:
        session.execute(statement)
