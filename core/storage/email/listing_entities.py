"""邮箱池常规分页和分面使用行表映射；使用历史筛选由专用读模型负责。"""
from sqlalchemy import BigInteger, Text, bindparam, cast, func, literal, null, select, union_all
from sqlalchemy.dialects.postgresql import ARRAY
from core.storage.orm.record_entities import record_model
from core.storage.orm.record_statements import trusted_clause
from core.storage.orm.session import orm_session


def _pool(specs):
    parts = []
    for source, spec in specs.items():
        model = record_model(spec)
        parts.append(select(literal(source).label('source'), model.id, model.email, model.created_at,
            model.updated_at, model.status, model.used_at, model.registered_account_id, model.data))
    return union_all(*parts).subquery('p')


def _safe_data(pool):
    hidden = ['password', 'client_id', 'refresh_token', 'access_token', 'totp_secret', 'proxy_used',
        'code_url', 'copy_line', 'account_copy_line', 'original_line', 'api_key', 'api_base',
        'credential_ref', 'inbox_profile_id', 'inbox_locator', 'mailbox', 'mailbox_id', 'lease_id',
        'local_inbox_profile_id', 'local_acquisition_id', 'local_owner_kind', 'local_owner_id', 'butler_handoff']
    flags = []
    for name in ('password', 'client_id', 'refresh_token', 'code_url'):
        flags.extend(('has_' + name, func.nullif(func.btrim(func.coalesce(pool.c.data[name].astext, '')), '').is_not(None)))
    return pool.c.data.op('-')(bindparam('hidden', hidden, type_=ARRAY(Text))).op('||')(
        func.jsonb_build_object(*flags))


def page(conn, specs, where, params, request):
    pool = _pool(specs)
    predicate = trusted_clause(' AND '.join(where), params)
    aggregate = select(func.count().label('total'), func.max(pool.c.updated_at).label('latest')).where(predicate)
    columns = [getattr(pool.c, name) for name in ('source', 'id', 'email', 'created_at', 'updated_at', 'status', 'used_at')]
    columns.extend((cast(null(), BigInteger).label('registered_account_id'), _safe_data(pool).label('data'),
        (func.nullif(func.btrim(pool.c.data['access_token'].astext), '').is_not(None)).label('has_pool_access_token')))
    statement = select(*columns).where(predicate).order_by(func.coalesce(pool.c.data['imported_at'].astext,
        pool.c.created_at, pool.c.used_at, '').desc(), pool.c.id.desc()).limit(request.limit).offset(request.offset)
    with orm_session(conn) as session:
        return dict(session.execute(aggregate).mappings().one()), [dict(row) for row in session.execute(statement).mappings()]


def facets(conn, specs, visible):
    pool = _pool(specs)
    predicate = trusted_clause(visible)
    source = select(literal('source').label('facet'), pool.c.source.label('value'), func.count().label('count')).where(
        predicate).group_by(pool.c.source)
    status = func.lower(func.coalesce(pool.c.status, ''))
    states = select(literal('status').label('facet'), status.label('value'), func.count().label('count')).where(predicate).group_by(status)
    with orm_session(conn) as session:
        return [dict(row) for row in session.execute(union_all(source, states)).mappings()]
