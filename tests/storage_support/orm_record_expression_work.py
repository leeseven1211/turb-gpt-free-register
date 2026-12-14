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
