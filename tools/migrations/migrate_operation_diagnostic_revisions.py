#!/usr/bin/env python3
"""只读预览、显式创建或核验诊断修订与维护清单的 v6 表。"""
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
from core.storage.operations import common, diagnostic_schema, permits, schema


def migrate(mode="preview"):
    if mode not in {"preview", "apply", "verify"}:
        raise ValueError("未知迁移操作")
    postgres._guard_production_schema()
    if "unittest" in sys.modules and common._schema_name() != postgres.schema_name():
        raise RuntimeError("测试迁移的 OPERATION_TASK_DB_SCHEMA 必须与当前隔离测试 schema 一致")
    domain = permits._settlement_domain().domain_id
    with common._connect() as conn, conn.cursor() as cur:
        if mode == "apply":
            records.lock_task_schema(conn, common._schema_name())
        else:
            cur.execute("SET TRANSACTION READ ONLY")
        v5 = schema._migration_completed(cur, domain, 5)
        if mode == "apply":
            if not v5:
                raise RuntimeError("请先完成任务诊断 v5 迁移")
            schema._require_diagnostic_columns(cur)
            diagnostic_schema.create(cur)
            diagnostic_schema.require(cur)
            cur.execute(f"INSERT INTO {common._table(schema._SCHEMA_MIGRATIONS)} (domain_id,version) "
                        "VALUES (%s,%s) ON CONFLICT DO NOTHING", (domain, diagnostic_schema.VERSION))
        result = diagnostic_schema.state(cur)
        v6 = schema._migration_completed(cur, domain, diagnostic_schema.VERSION)
        return {**result, "v5": v5, "v6": v6, "schema": common._schema_name(),
                "ready": bool(v5 and v6 and not result["missing"] and not result["invalid"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--apply", action="store_true")
    group.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    ensure_loaded()
    result = migrate("apply" if args.apply else "verify" if args.verify else "preview")
    print(json.dumps(result, ensure_ascii=False))
    return 2 if args.verify and not result["ready"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
