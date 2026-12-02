#!/usr/bin/env python3
"""预览、应用或核验统一任务 Run 的三个诊断列。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.env_loader import ensure_loaded
from core.storage import postgres, records
from core.storage.operations import common, permits, schema


def _report(cur, domain_id: str) -> dict:
    state = schema._diagnostic_schema_state(cur)
    v4 = schema._migration_completed(cur, domain_id, schema._DIAGNOSTIC_PREDECESSOR)
    v5 = schema._migration_completed(cur, domain_id, schema._DIAGNOSTIC_VERSION)
    return {
        **state, "schema": common._schema_name(), "v4": v4, "v5": v5,
        "ready": bool(state["table_present"] and not state["missing"] and not state["invalid"] and v4 and v5),
    }


def migrate(mode: str = "preview") -> dict:
    if mode not in {"preview", "apply", "verify"}:
        raise ValueError("未知迁移操作")
    postgres._guard_production_schema()
    if "unittest" in sys.modules and common._schema_name() != postgres.schema_name():
        raise RuntimeError("测试迁移的 OPERATION_TASK_DB_SCHEMA 必须与当前隔离测试 schema 一致")
    domain_id = permits._settlement_domain().domain_id
    with common._connect() as conn, conn.cursor() as cur:
        if mode == "apply":
            records.lock_task_schema(conn, common._schema_name())
        else:
            cur.execute("SET TRANSACTION READ ONLY")
        before = _report(cur, domain_id)
        if mode != "apply" or before["ready"]:
            return before
        if not before["table_present"] or not before["v4"]:
            raise RuntimeError("请先完成当前结算域的 v4 迁移，再应用任务诊断迁移")
        if before["invalid"]:
            raise RuntimeError("任务诊断列定义不符：" + ", ".join(before["invalid"]))
        if before["missing"]:
            additions = ", ".join("ADD COLUMN " + schema._diagnostic_column_sql(name) for name in before["missing"])
            cur.execute(f"ALTER TABLE {common._table('operation_runs')} {additions}")
        schema._require_diagnostic_columns(cur)
        table = common._table(schema._SCHEMA_MIGRATIONS)
        cur.execute(f"INSERT INTO {table} (domain_id, version) VALUES (%s,%s) ON CONFLICT DO NOTHING",
                    (domain_id, schema._DIAGNOSTIC_VERSION))
        return _report(cur, domain_id)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true", help="在一个事务中增加诊断列并登记版本")
    group.add_argument("--verify", action="store_true", help="只读核验列定义和版本标记")
    parser.add_argument("--json", action="store_true", help="紧凑 JSON 输出")
    args = parser.parse_args()
    ensure_loaded()
    mode = "apply" if args.apply else "verify" if args.verify else "preview"
    result = migrate(mode)
    print(json.dumps(result, ensure_ascii=False, indent=None if args.json else 2))
    return 2 if args.verify and not result["ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
