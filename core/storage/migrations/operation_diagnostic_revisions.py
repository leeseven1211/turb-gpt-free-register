"""任务诊断迁移的数据库操作。"""
from __future__ import annotations
from core.storage.operations import common, permits, schema, diagnostic_schema
from core.storage import postgres, records
import sys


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
