#!/usr/bin/env python3
"""独立预览、并发建立及核验任务诊断的三个窄表达式索引。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.env_loader import ensure_loaded
from core.storage import postgres
from core.storage.operations import common
from psycopg.rows import dict_row

INDEX_PATHS = {
    'idx_operation_runs_diagnostic_reason': 'primary,reason_code',
    'idx_operation_runs_diagnostic_category': 'primary,category',
    'idx_operation_runs_diagnostic_step': 'primary,location,step_id',
}


def inspect_indexes(cur) -> dict:
    cur.execute("""SELECT c.relname AS name, i.indisvalid AS valid, i.indisready AS index_ready,
        i.indrelid = to_regclass(%s) AS target_matches,
        pg_get_indexdef(i.indexrelid) AS definition, pg_get_expr(i.indpred,i.indrelid) AS predicate,
        am.amname AS method, i.indnkeyatts AS key_count, i.indnatts AS attribute_count,
        i.indisunique AS unique, i.indisexclusion AS exclusion,
        ARRAY(SELECT pg_get_indexdef(i.indexrelid, position, true)
              FROM generate_series(1,i.indnkeyatts) position ORDER BY position) AS keys,
        i.indoption::smallint[] AS options
        FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid JOIN pg_namespace n ON n.oid=c.relnamespace
        JOIN pg_am am ON am.oid=c.relam
        WHERE n.nspname=%s AND c.relname=ANY(%s)""", (common._table('operation_runs'), common._schema_name(), list(INDEX_PATHS)))
    found = {row['name']: dict(row) for row in cur.fetchall()}
    states = []
    for name, path in INDEX_PATHS.items():
        row = found.get(name)
        # pg_get_indexdef 的逐键形式不包含排序选项；indoption 的 DESC/NULLS FIRST 位另行核对。
        expected = bool(row and row['target_matches'] and row['method'] == 'btree'
                        and row['key_count'] == row['attribute_count'] == 4
                        and not row['unique'] and not row['exclusion']
                        and row['keys'] == [f"(diagnostic #>> '{{{path}}}'::text[])", 'task_id', 'run_no', 'id']
                        and row['options'] == [0, 0, 3, 3]
                        and row['predicate'] == '(diagnostic IS NOT NULL)')
        states.append({'name': name, 'present': row is not None, 'valid': bool(row and row['valid'] and row['index_ready']),
                       'definition_matches': expected})
    return {'schema': common._schema_name(), 'indexes': states,
            'ready': all(row['valid'] and row['definition_matches'] for row in states)}


def migrate(mode: str = 'preview') -> dict:
    if mode not in {'preview', 'apply', 'verify'}:
        raise ValueError('未知索引迁移操作')
    postgres._guard_production_schema()
    if 'unittest' in sys.modules and common._schema_name() != postgres.schema_name():
        raise RuntimeError('测试索引迁移必须使用同一独立 schema')
    # dedicated 使用 autocommit，CREATE INDEX CONCURRENTLY 不进入请求或初始化事务。
    with postgres.connect_dedicated() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute("SET statement_timeout='15min'")
        cur.execute("SET lock_timeout='5s'")
        before = inspect_indexes(cur)
        if mode != 'apply' or before['ready']:
            return before
        for item in before['indexes']:
            if item['present'] and not item['definition_matches']:
                raise RuntimeError(f"诊断索引定义不匹配：{item['name']}")
        for item in before['indexes']:
            name = item['name']
            if item['valid']:
                continue
            if item['present']:
                cur.execute(f'DROP INDEX CONCURRENTLY {common._quote(common._schema_name())}.{common._quote(name)}')
            path = INDEX_PATHS[name]
            cur.execute(f"CREATE INDEX CONCURRENTLY IF NOT EXISTS {common._quote(name)} "
                        f"ON {common._table('operation_runs')} ((diagnostic #>> '{{{path}}}'), task_id, run_no DESC, id DESC) "
                        'WHERE diagnostic IS NOT NULL')
        return inspect_indexes(cur)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--apply', action='store_true')
    group.add_argument('--verify', action='store_true')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    ensure_loaded()
    result = migrate('apply' if args.apply else 'verify' if args.verify else 'preview')
    print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))
    return 2 if args.verify and not result['ready'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
