"""映射行表条件的隔离数据库往返。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def exercise_expression_inputs():
    require_isolated()
    records.init()
    ids = [records.insert_row(records.ACCOUNTS, {'email': f'expr-{i}@invalid.example'}) for i in range(2)]
    rows = records.list_rows(records.ACCOUNTS, where=lambda row: row.id.in_(ids),
                             order_by=lambda row: (row.id.desc(),))
    total = records.count_rows(records.ACCOUNTS, where=lambda row: row.id.in_(ids))
    changed = records.patch_rows_where(records.ACCOUNTS, changes={'note': 'mapped'},
                                       where=lambda row: row.id.in_(ids))
    claimed = records.claim_row(records.ACCOUNTS, ids[0], changes={'note': 'claimed'},
                                guard=lambda row: row.data['note'].astext == 'mapped')
    returned = records.patch_rows_where_returning(records.ACCOUNTS, changes={'note': 'returned'},
                                                  where=lambda row: row.id == ids[1], id_only=True)
    deleted = records.delete_rows_where_returning(records.ACCOUNTS, where=lambda row: row.id.in_(ids))
    return ids, rows, total, changed, claimed, returned, deleted


def historical_complex_matches():
    require_isolated()
    row_id = records.insert_row(records.ACCOUNTS, {'email': 'fragment@invalid.example', 'url': 'scheme:literal'})
    found = records.list_rows(records.ACCOUNTS, where=(
        "data->>'url' = 'scheme:literal' AND email LIKE 'fragment%%'::text "
        "AND NOT EXISTS (SELECT 1 WHERE %s <> %s) "
        "AND id IN (WITH candidate AS (SELECT %s::bigint AS id) SELECT id FROM candidate)"
    ), params=(row_id, row_id, row_id))
    return row_id, found


def historical_extra_column_and_empty_queries():
    """旧 schema 的非模型列仍可过滤/排序，空条件不触发 ORM 布尔求值。"""
    require_isolated()
    from core.storage import postgres
    from tests.storage_support.orm_rows import create_explicit_spec_table
    from sqlalchemy import event
    from sqlalchemy.orm import Session

    spec = create_explicit_spec_table()
    ids = [records.insert_row(spec, {'name': f'legacy-{i}'}) for i in range(2)]
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute(f'ALTER TABLE {postgres.qualified(spec.name)} ADD COLUMN legacy_rank INTEGER')
        cursor.execute(f'UPDATE {postgres.qualified(spec.name)} SET legacy_rank = %s WHERE id = %s', (2, ids[0]))
        cursor.execute(f'UPDATE {postgres.qualified(spec.name)} SET legacy_rank = %s WHERE id = %s', (1, ids[1]))
    selected = records.list_rows(spec, where='legacy_rank = %s', params=(2,), order_by='legacy_rank DESC')
    ordered = records.list_rows(spec, order_by='legacy_rank ASC')
    empty_counts = [records.count_rows(spec, where=condition) for condition in (None, False, '')]
    statements = []

    def observe(state):
        statements.append(str(state.statement))

    event.listen(Session, 'do_orm_execute', observe)
    try:
        empty_rows = [records.list_rows(spec, where=condition, order_by=order)
                      for condition, order in ((None, ''), (False, ()), ('', lambda model: ()))]
    finally:
        event.remove(Session, 'do_orm_execute', observe)
    return ids, selected, ordered, empty_counts, empty_rows, statements
