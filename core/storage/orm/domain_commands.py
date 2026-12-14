"""领域仓储的 ORM 执行适配，仅接收表达式并复制结果。"""
from core.storage.orm.session import orm_session


def one(connection, statement, *, schema=None):
    with orm_session(connection) as session:
        if schema is not None:
            session.connection().execution_options(schema_translate_map={"turb": schema})
        row = session.execute(statement.execution_options(synchronize_session=False)).mappings().first()
        return dict(row) if row is not None else None


def all_rows(connection, statement, *, schema=None):
    with orm_session(connection) as session:
        if schema is not None:
            session.connection().execution_options(schema_translate_map={"turb": schema})
        return [dict(row) for row in session.execute(statement.execution_options(synchronize_session=False)).mappings()]


def execute(connection, statement, parameters=None, *, schema=None):
    with orm_session(connection) as session:
        if schema is not None:
            session.connection().execution_options(schema_translate_map={"turb": schema})
        result = session.execute(statement.execution_options(synchronize_session=False), parameters)
        return getattr(result, "rowcount", None)


def columns(model):
    return [getattr(model, column.key) for column in model.__table__.columns]


def equal(column, value):
    """保留旧参数等号对 SQL NULL 的三值逻辑，不改写为 IS NULL。"""
    from sqlalchemy import bindparam
    return column == bindparam(None, value, type_=column.type, unique=True)


def json_value(value):
    """对应旧 json.dumps 后的显式 JSON null，区别于 SQL NULL。"""
    from sqlalchemy.dialects.postgresql import JSONB
    return JSONB.NULL if value is None else value
