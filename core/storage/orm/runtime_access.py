"""运行实体的有限语句执行；所有输入必须是映射语句，事务仍归已有连接。"""
from contextlib import contextmanager
import json

from sqlalchemy import inspect

from core.storage import postgres
from core.storage.orm.session import orm_session


def columns(model):
    return [getattr(model, field.key).label(field.columns[0].name)
            for field in inspect(model).column_attrs]


@contextmanager
def runtime_session(connection, *, permit_schema=None, operation_schema=None):
    from core.storage.operations import common
    domain = common.current_settlement_domain()
    with orm_session(connection) as session:
        session.bind.execution_options(schema_translate_map={
            'turb': operation_schema or common._schema_name(),
            'permit': permit_schema or (domain.permit_schema if domain else postgres.schema_name()),
        })
        yield session


def rows(connection, statement, **schemas):
    with runtime_session(connection, **schemas) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def first(connection, statement, **schemas):
    with runtime_session(connection, **schemas) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None


def change(connection, statement, **schemas):
    with runtime_session(connection, **schemas) as session:
        return session.execute(statement, execution_options={'synchronize_session': False}).rowcount


def payload(value):
    """复用原事件/任务JSON脱敏规则；不把JSON文本作为字符串再编码。"""
    from core.storage.operations import common
    return json.loads(common._json(value))
