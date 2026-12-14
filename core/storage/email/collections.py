"""邮箱本地事实共用的集合 SQL；不接触网络或运行控制。"""
from collections import defaultdict
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.record_statements import promoted_values
from core.storage.orm.session import orm_session

from core.storage import postgres as pg, records as store


def lock_keys(conn, keys):
    keys = sorted(set(keys))
    if keys:
        with conn.cursor() as cur:
            cur.execute('SELECT pg_advisory_xact_lock(hashtextextended(key,0)) FROM '
                '(SELECT unnest(%s::text[]) AS key ORDER BY key) ordered', (keys,))
            cur.fetchall()


def insert_many(conn, spec, payloads, *, conflict_key=None):
    """保留 records 的字段拆分/派生规则；每组同构行一条 INSERT RETURNING。"""
    groups = defaultdict(list)
    for raw in payloads:
        body = dict(raw)
        body.setdefault('created_at', store._now())
        body.setdefault('updated_at', body['created_at'])
        promoted, rest = store._split(spec, body, partial=False)
        value = {**promoted, 'data': rest}
        groups[tuple(sorted(value))].append(value)
    result = []
    model = record_model(spec)
    for fields, values in groups.items():
        # 500行一块只限制 SQL 体积，调用方拥有整体事务边界。
        for offset in range(0, len(values), 500):
            rows = [promoted_values(spec, row) for row in values[offset:offset + 500]]
            statement = insert(model).values(rows)
            if conflict_key:
                key = getattr(model, conflict_key)
                statement = statement.on_conflict_do_nothing(index_elements=[key], index_where=key.is_not(None))
            with orm_session(conn) as session:
                result.extend(store.merge_row(spec, entity_row(spec, row)) for row in session.scalars(statement.returning(model)))
    return result


def patch_many(conn, spec, changes):
    from core.storage.email.bulk_mutations import _patch_many
    _patch_many(conn, spec, changes)
