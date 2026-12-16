"""刷新协议旧配置的有限 ORM 操作；锁、加密、CAS 与事务归配置领域。"""
from sqlalchemy import delete, insert, select, update

from core.storage.orm.runtime_entities import RuntimeConfigHistory as History
from core.storage.orm.runtime_entities import RuntimeConfigMeta as Meta
from core.storage.orm.runtime_entities import RuntimeConfigValue as Value
from core.storage.orm.session import orm_session


def locked_values(connection, keys):
    """仅锁定并读取本次限定旧键的原密文；不查询无关配置。"""
    statement = select(Value.key, Value.value_encrypted).where(Value.key.in_(keys)).order_by(Value.key).with_for_update()
    with orm_session(connection) as session:
        return dict(session.execute(statement).all())


def retire(connection, payload, revision, source):
    """保留旧密文及加密退役标记，删除当前覆盖并一次推进版本。"""
    with orm_session(connection) as session:
        session.execute(insert(History), [{**item, "revision": revision, "source": source} for item in payload])
        session.execute(delete(Value).where(Value.key.in_([item["key"] for item in payload])))
        session.execute(update(Meta).where(Meta.id == 1).values(revision=revision))
