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
            'record': postgres.schema_name(),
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


def recordset(values, *, text='', bigint='', json_fields=''):
    """保留固定一份 JSONB 输入的集合操作，不膨胀为逐项 SQL 参数。"""
    from sqlalchemy import BigInteger, Text, bindparam, column, func
    from sqlalchemy.dialects.postgresql import JSONB
    fields = [column(name, kind) for names, kind in
              ((text, Text), (bigint, BigInteger), (json_fields, JSONB)) for name in names.split()]
    return func.jsonb_to_recordset(bindparam('payload', values, type_=JSONB)).table_valued(
        *fields).render_derived(name='s', with_types=True)


def any_values(field, values):
    """沿用数组绑定，集合大小不扩大 SQL 绑定参数数量。"""
    from sqlalchemy import any_, bindparam
    from sqlalchemy.dialects.postgresql import ARRAY
    return field == any_(bindparam('keys', values, type_=ARRAY(field.type), unique=True))
