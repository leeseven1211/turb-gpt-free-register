"""账号列表的实体聚合及常规/深页读取；密码共享基集由原专用查询拥有。"""
from sqlalchemy import BigInteger, Text, cast, func, literal_column, select
from sqlalchemy.orm import aliased
from core.storage import records
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session
from core.storage.query_support import _text


def aggregate(conn, where, params, *, version=False):
    model = aliased(record_model(records.ACCOUNTS), name='a')
    columns = [func.count().label('total'), func.max(model.updated_at).label('latest')]
    if version:
        columns.append(func.sum(cast(cast(literal_column('a.xmin'), Text), BigInteger)).label('version'))
    statement = select(*columns).select_from(model)
    if where:
        statement = statement.where(trusted_clause(' AND '.join(where), params))
    with orm_session(conn) as session:
        return dict(session.execute(statement).mappings().one())


def page(conn, fields, data_expression, where, params, request, *, total, plan, q, date_from, date_to):
    model = aliased(record_model(records.ACCOUNTS), name='a')
    predicate = trusted_clause(' AND '.join(where), params) if where else True
    columns = [*(getattr(model, name) for name in fields), literal_column(data_expression).label('data')]
    statement = select(*columns)
    narrow = (total >= 100000 and request.offset > 0 and request.offset * 10 >= total
        and not any((plan, q, date_from, date_to)) and not any(_text(value) for value in request.filters.values()))
    if narrow:
        ids = select(model.id).where(predicate).order_by(model.id.desc()).limit(request.limit).offset(
            request.offset).cte('account_page_ids').prefix_with('MATERIALIZED')
        statement = statement.join(ids, ids.c.id == model.id).order_by(model.id.desc())
    else:
        statement = statement.where(predicate).order_by(model.id.desc()).limit(request.limit).offset(request.offset)
    with orm_session(conn) as session:
        return [dict(row) for row in session.execute(statement).mappings()]
