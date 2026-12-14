"""任务列表读取的JIT、计划与查询次数观测；不回传SQL或句柄。"""
from contextlib import contextmanager
from unittest.mock import patch
import psycopg
from core import operation_task_store
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def current_jit():
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute('SHOW jit')
        return cur.fetchone()['jit']


@contextmanager
def trace_jit_modes():
    require_isolated()
    modes = {}
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        for name, marker in (('列表', 'page_ids AS MATERIALIZED'), ('筛选统计', 'WITH facet_current_runs AS MATERIALIZED')):
            if marker in str(statement):
                with cursor.connection.cursor() as probe:
                    execute(probe, 'SHOW jit')
                    modes[name] = probe.fetchone()['jit']
        return execute(cursor, statement, params, **kwargs)

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield modes


def list_with_caller_jit_on():
    require_isolated()
    with operation_task_store._connect() as conn, conn.cursor() as cur:
        cur.execute('SET LOCAL jit = on')
        with common.settlement_scope(None, conn=conn):
            operation_task_store.list_tasks(public_status=True, page_size=20)
        cur.execute('SHOW jit')
        return cur.fetchone()['jit']


@contextmanager
def trace_running_candidates():
    require_isolated()
    recorded = []
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        result = execute(cursor, statement, params, **kwargs)
        if 'running_task_candidates' in str(statement):
            recorded.append(tuple(params))
        return result

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield recorded


@contextmanager
def trace_facet_plans():
    require_isolated()
    plans = []
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        result = execute(cursor, statement, params, **kwargs)
        if [column.name for column in cursor.description or ()] == ['facet', 'value', 'count']:
            with cursor.connection.cursor() as probe:
                execute(probe, 'EXPLAIN (FORMAT JSON) ' + statement, params)
                plans.append(probe.fetchone()['QUERY PLAN'][0]['Plan'])
        return result

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield plans


_FACETS = ('task_type', 'status', 'target_status', 'stage', 'run_count')


def _facet_contract(statement, params):
    return {
        'current_run_materializations': statement.count('facet_current_runs AS MATERIALIZED'),
        'candidate_materializations': statement.count('facet_candidates AS MATERIALIZED'),
        'lateral_joins': statement.count('CROSS JOIN LATERAL'),
        'has_group_lateral': 'FROM facet_groups candidate CROSS JOIN LATERAL' in statement,
        'matches_columns': {facet for facet in _FACETS if f' AS matches_{facet}' in statement},
        'count_columns': {facet for facet in _FACETS if f'COUNT(*) FILTER (WHERE matches_{facet}) AS count_{facet}' in statement},
        'value_rows': {facet for facet in _FACETS if f"('{facet}',candidate.value_{facet},candidate.count_{facet})" in statement},
        'matches_count': statement.count(' AS matches_'), 'params': list(params or ()),
    }


@contextmanager
def trace_facet_contracts():
    require_isolated()
    queries = []
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        result = execute(cursor, statement, params, **kwargs)
        columns = [column.name for column in cursor.description or ()]
        if columns == ['facet', 'value', 'count'] or all(key in columns for key in ('__facet', '__value', '__count')):
            queries.append(_facet_contract(statement, params))
        return result

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield queries


@contextmanager
def count_facet_queries():
    require_isolated()
    queries = []
    execute = psycopg.Cursor.execute

    def trace(cursor, statement, params=None, **kwargs):
        if 'WITH facet_current_runs AS MATERIALIZED' in str(statement):
            queries.append(True)
        return execute(cursor, statement, params, **kwargs)

    with patch.object(psycopg.Cursor, 'execute', trace):
        yield queries
