"""运行配置的实体读取、集合写入；不拥有建表、锁或事务。"""
from sqlalchemy import Text, column, func, select, update
from sqlalchemy.dialects.postgresql import JSONB, insert

from core.storage.orm.runtime_entities import RuntimeConfigHistory as History
from core.storage.orm.runtime_entities import RuntimeConfigMeta as Meta
from core.storage.orm.runtime_entities import RuntimeConfigValue as Value
from core.storage.orm.session import orm_read_session, orm_session


def metadata(connection, *, for_update=False):
    statement = select(Meta.active, Meta.revision).where(Meta.id == 1)
    if for_update:
        statement = statement.with_for_update()
    scope = orm_session if for_update else orm_read_session
    with scope(connection) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def snapshot(connection, keys):
    from sqlalchemy import and_, any_, bindparam
    from sqlalchemy.dialects.postgresql import ARRAY
    join = Meta.active.is_(True)
    if keys is not None:
        join = and_(join, Value.key == any_(bindparam('keys', keys, type_=ARRAY(Text))))
    statement = select(Meta.active, Meta.revision, Value.key, Value.value_encrypted).select_from(
        Meta,
    ).outerjoin(Value, join).where(Meta.id == 1).order_by(Value.key)
    with orm_read_session(connection) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def encrypted_values(connection):
    with orm_session(connection) as session:
        return dict(session.execute(select(Value.key, Value.value_encrypted)).all())


def write(connection, payload, revision, source, activate):
    from sqlalchemy import bindparam
    with orm_session(connection) as session:
        if payload:
            # 保持每份配置固定两条集合写入，不逐键执行或扩大 SQL 参数数量。
            rows = func.jsonb_to_recordset(bindparam('payload', payload, type_=JSONB)).table_valued(
                column('key', Text), column('old_value_encrypted', Text),
                column('new_value_encrypted', Text),
            ).render_derived(name='s', with_types=True)
            history = insert(History).from_select(
                ['revision', 'key', 'old_value_encrypted', 'new_value_encrypted', 'source'],
                select(bindparam('revision', revision), rows.c.key, rows.c.old_value_encrypted,
                       rows.c.new_value_encrypted, bindparam('source', source)).order_by(rows.c.key),
                include_defaults=False,
            )
            session.execute(history)
            values = insert(Value).from_select(
                ['key', 'value_encrypted', 'updated_revision'],
                select(rows.c.key, rows.c.new_value_encrypted,
                       bindparam('revision', revision)).order_by(rows.c.key), include_defaults=False,
            )
            session.execute(values.on_conflict_do_update(index_elements=[Value.key], set_={
                'value_encrypted': values.excluded.value_encrypted,
                'updated_revision': values.excluded.updated_revision, 'updated_at': func.now(),
            }))
        session.execute(update(Meta).where(Meta.id == 1).values(
            active=Meta.active | bool(activate), revision=revision,
        ))


def initialize_metadata(connection):
    with orm_session(connection) as session:
        session.execute(insert(Meta).values(id=1).on_conflict_do_nothing())
