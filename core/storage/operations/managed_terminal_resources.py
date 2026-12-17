"""终态集合写前完整锁定资源，写后核对同一集合的实际状态。"""
from collections.abc import Mapping

from sqlalchemy import select

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from . import common
from .managed_terminal_locks import _Fallback
from .settlement_identity import _digest, _protocol


def _lock_statement(run_ids):
    expected = select(Resource.id).where(entities.any_values(Resource.run_id, run_ids)) \
        .cte('terminal_expected_resources').prefix_with('MATERIALIZED')
    locked = select(*entities.columns(Resource)).join(expected, expected.c.id == Resource.id) \
        .order_by(Resource.id).with_for_update(of=Resource, skip_locked=True) \
        .cte('terminal_locked_resources').prefix_with('MATERIALIZED')
    return select(expected.c.id.label('_expected_id'), *locked.c).select_from(
        expected.outerjoin(locked, locked.c.id == expected.c.id))


def _lock_resources(connection, run_ids):
    rows = entities.rows(connection, _lock_statement(run_ids))
    if any(row['id'] != row['_expected_id'] for row in rows):
        raise _Fallback()
    result = {}
    for row in rows:
        row.pop('_expected_id')
        if not isinstance(common._decode(row.get('detail')), Mapping):
            raise _Fallback()
        if row['id'] in result:
            raise _Fallback()
        result[row['id']] = row
    return result


def _fresh_resources(connection, run_ids, before):
    rows = entities.rows(connection, select(*entities.columns(Resource)).where(
        entities.any_values(Resource.run_id, run_ids)).order_by(Resource.id))
    fresh = {row['id']: row for row in rows}
    if len(rows) != len(fresh) or set(fresh) != set(before):
        raise _protocol().OperationSettlementPending('终态集合写入期间资源集合发生变化')
    immutable = ('run_id', 'resource_uuid', 'resource_type', 'provider', 'external_id', 'released_at')
    for key, old in before.items():
        new = fresh[key]
        if any(new[field] != old[field] for field in immutable):
            raise _protocol().OperationSettlementPending('终态集合写入期间资源身份发生变化')
        old_detail, new_detail = common._decode(old['detail']), common._decode(new['detail'])
        original = _digest(old_detail)
        if old['state'] == 'acquired':
            allowed = {original, _digest({**old_detail, 'terminal_run_status': 'success'})}
            if new['state'] not in {'acquired', 'reconciliation_required'} or _digest(new_detail) not in allowed:
                raise _protocol().OperationSettlementPending('终态集合写入期间资源状态发生变化')
        elif new['state'] != old['state'] or _digest(new_detail) != original:
            raise _protocol().OperationSettlementPending('终态集合写入期间资源状态发生变化')
    return rows
