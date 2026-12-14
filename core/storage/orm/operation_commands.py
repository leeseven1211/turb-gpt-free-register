"""任务实体的有限会话辅助；会话复用调用方连接及事务。"""
from contextlib import contextmanager

from sqlalchemy import Text, cast, func, insert, select, update

from core.storage import postgres
from core.storage.orm.session import orm_session


@contextmanager
def operation_session(connection):
    from core.storage.operations import common
    with orm_session(connection) as session:
        session.bind.execution_options(schema_translate_map={"turb": common._schema_name(), "record": postgres.schema_name()})
        yield session


def columns(model):
    return [getattr(model, field.key) for field in model.__table__.columns]


def rows(connection, statement):
    with operation_session(connection) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def first(connection, statement):
    with operation_session(connection) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def by_id(connection, model, identity, *, lock=False):
    statement = select(*columns(model)).where(model.id == identity)
    if lock:
        statement = statement.with_for_update()
    return first(connection, statement)


def insert_returning(connection, model, values):
    return first(connection, insert(model).values(**values).returning(*columns(model)))


def change(connection, model, values, *conditions):
    with operation_session(connection) as session:
        return session.execute(update(model).values(**values).where(*conditions),
                               execution_options={"synchronize_session": False}).rowcount


def jsonb_object(*values):
    """多态 JSON 函数的字符串常量显式为 text，不新增数据库读取。"""
    return func.jsonb_build_object(*(cast(value, Text) if isinstance(value, str) else value for value in values))
