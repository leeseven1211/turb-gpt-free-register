"""批次投影与批内邮箱索引的隔离旧库、并发和目录断言。"""
import logging
from contextlib import contextmanager
from unittest.mock import patch

from core.storage import postgres, records
from core.storage.operations import common, permits, schema
from tests.storage_support.isolation import require_isolated
from tools.test_isolated import _validate_schema


def _domain():
    require_isolated()
    _validate_schema(common._schema_name())
    return permits._settlement_domain().domain_id


def task_state():
    domain = _domain()
    with common._connect() as conn:
        versions = conn.execute(
            f"SELECT version FROM {common._table('operation_schema_migrations')} "
            "WHERE domain_id=%s ORDER BY version", (domain,),
        ).fetchall()
        indexes = conn.execute("""
            SELECT relname, i.indisunique, i.indimmediate, pg_get_indexdef(i.indexrelid,1,false) AS key
            FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
            WHERE i.indrelid=to_regclass(%s) AND i.indisunique AND i.indisvalid AND NOT i.indisprimary
        """, (common._table("operation_projection_queue"),)).fetchall()
        objects = conn.execute("""
            SELECT to_regclass(%s) IS NOT NULL AS requests,
                   pg_get_indexdef(to_regclass(%s),1,false) AS attempt,
                   pg_get_indexdef(to_regclass(%s),1,false) AS item_run
        """, (common._table("operation_projection_requests"), common._table("idx_operation_tasks_attempt_id"),
              common._table("idx_operation_batch_items_run")))
        return [row["version"] for row in versions], {row["relname"]: row["key"] for row in indexes}, objects.fetchone()


def prepare_v7(mode="redundant"):
    domain = _domain()
    queue = common._table("operation_projection_queue")
    with common._connect() as conn:
        conn.execute(f"DELETE FROM {common._table('operation_schema_migrations')} WHERE domain_id=%s AND version=8",
                     (domain,))
        conn.execute(f"DROP TABLE {common._table('operation_projection_requests')}")
        conn.execute(f"DROP INDEX {common._table('idx_operation_tasks_attempt_id')}")
        conn.execute(f"DROP INDEX {common._table('idx_operation_batch_items_run')}")
        if mode in {"standalone", "absent", "foreign_key"}:
            conn.execute(f"ALTER TABLE {queue} DROP CONSTRAINT operation_projection_queue_batch_id_key")
        if mode != "absent":
            column = "id" if mode == "different" else "batch_id"
            conn.execute(f"CREATE UNIQUE INDEX uq_operation_projection_queue_batch ON {queue} ({column})")
        if mode == "foreign_key":
            conn.execute(f"CREATE TABLE {common._table('queue_reference')} (batch_id BIGINT REFERENCES {queue}(batch_id))")
            conn.execute(f"ALTER TABLE {queue} ADD CONSTRAINT operation_projection_queue_batch_id_key UNIQUE(batch_id)")
        if mode == "bad_attempt":
            conn.execute(f"CREATE INDEX idx_operation_tasks_attempt_id ON {common._table('operation_tasks')} (account_id)")
        conn.execute(f"""INSERT INTO {common._table('operation_batches')}
                         (batch_uuid,source_system,source_id,batch_type,title)
                         VALUES ('test','test','test','registration','旧批次')""")
        conn.execute(f"""INSERT INTO {queue}(batch_id,attempts,dirty,source_version)
                         SELECT id,41,true,99 FROM {common._table('operation_batches')}""")


def migrate_v8():
    """模拟普通 v7 冷启动，禁止重跑无关 DDL。"""
    domain = _domain()
    with patch.object(schema, "_FORCE_SCHEMA_CHECK", False), \
            patch.object(schema, "_apply_operation_schema", side_effect=AssertionError("意外重建全部任务表")):
        schema._ensure_operation_schema(domain)


def queue_result():
    _domain()
    with common._connect() as conn:
        queue = common._table("operation_projection_queue")
        conn.execute(f"""INSERT INTO {queue}(batch_id)
                         SELECT id FROM {common._table('operation_batches')}
                         ON CONFLICT(batch_id) DO NOTHING""")
        return conn.execute(f"SELECT attempts,dirty,source_version FROM {queue}").fetchall()


@contextmanager
def queue_reader():
    _domain()
    with common._connect() as conn:
        conn.execute(f"SELECT 1 FROM {common._table('operation_projection_queue')}")
        yield


def _mail_indexes():
    return {table: f"idx_{table}_batch_email_lower"
            for table in ("registration_jobs", "registration_batch_email_claims")}


def mail_state():
    require_isolated()
    with records._connect() as conn:
        versions = conn.execute(f"SELECT version FROM {postgres.qualified('record_store_schema_migrations')} "
                                "ORDER BY version").fetchall()
        found = {}
        for table, index in _mail_indexes().items():
            row = conn.execute("""
                SELECT pg_get_indexdef(indexrelid,1,false) AS first,
                       pg_get_indexdef(indexrelid,2,false) AS second
                FROM pg_index WHERE indexrelid=to_regclass(%s) AND indrelid=to_regclass(%s)
                AND indisvalid AND indisready AND NOT indisunique
            """, (postgres.qualified(index), postgres.qualified(table))).fetchone()
            if row:
                found[table] = tuple(row.values())
        return [row["version"] for row in versions], found


def prepare_v12(*, broken=False):
    require_isolated()
    with records._connect() as conn:
        conn.execute(f"DELETE FROM {postgres.qualified('record_store_schema_migrations')} WHERE version=13")
        for name in _mail_indexes().values():
            conn.execute(f"DROP INDEX IF EXISTS {postgres.qualified(name)}")
        if broken:
            conn.execute(f"CREATE INDEX idx_registration_jobs_batch_email_lower "
                         f"ON {postgres.qualified('registration_jobs')} (batch_id, email)")


def migrate_v13():
    require_isolated()
    with records._connect() as conn, patch.object(records, "_FORCE_SCHEMA_CHECK", False), \
            patch.object(records, "_apply_record_schema", side_effect=AssertionError("意外重建全部基础行表")):
        records.ensure_record_schema(conn)


def _seed_lookups(conn):
    """两个历史批次各 800 个目标，所有地址和任务均为合成数据。"""
    conn.execute(f"""INSERT INTO {common._table('registration_attempts')}(attempt_uuid)
                     SELECT 'attempt-'||n FROM generate_series(1,1600) n""")
    conn.execute(f"""INSERT INTO {common._table('operation_tasks')}
                     (task_uuid,source_system,source_id,task_type,target_type,attempt_id,requested_action)
                     SELECT 'task-'||id,'registration_chains',id::text,'registration','attempt',id,'registration'
                     FROM {common._table('registration_attempts')}""")
    conn.execute(f"""INSERT INTO {common._table('operation_runs')}
                     (run_uuid,task_id,run_no,source_system,source_id)
                     SELECT 'run-'||id,id,1,'registration_jobs',id::text FROM {common._table('operation_tasks')}""")
    conn.execute(f"""INSERT INTO {common._table('operation_batches')}
                     (batch_uuid,source_system,source_id,batch_type,title)
                     SELECT 'batch-'||n,'test',n::text,'registration','测试' FROM generate_series(1,2) n""")
    conn.execute(f"""INSERT INTO {common._table('operation_batch_items')}(batch_id,task_id,run_id,ordinal)
                     SELECT (id-1)/800+1,task_id,id,id FROM {common._table('operation_runs')}""")
    conn.execute(f"""INSERT INTO {postgres.qualified('registration_jobs')}
                     (batch_id,email,created_at,updated_at)
                     SELECT ((n-1)/800+1)::text,'A'||n||'@example.test','2026-11-01','2026-11-01'
                     FROM generate_series(1,1600) n""")
    conn.execute(f"""INSERT INTO {postgres.qualified('registration_batch_email_claims')}
                     (claim_key,batch_id,email,created_at,updated_at,claimed_at)
                     SELECT 'old-'||id,batch_id,email,created_at,updated_at,created_at
                     FROM {postgres.qualified('registration_jobs')}""")


def lookup_plans():
    """真实优化器对照。每个查询命中一条记录，比较同一事务中有无新索引的读块数。"""
    _domain()
    paths = {
        "idx_operation_tasks_attempt_id": (common._table("operation_tasks"), "attempt_id=702"),
        "idx_operation_batch_items_run": (common._table("operation_batch_items"), "run_id=702"),
        **{index: (postgres.qualified(table), "batch_id='1' AND lower(email)='a702@example.test'")
           for table, index in _mail_indexes().items()},
    }
    with common._connect() as conn:
        _seed_lookups(conn)
        for table, _ in paths.values():
            conn.execute(f"ANALYZE {table}")
        measured = {}
        for index, (table, predicate) in paths.items():
            qualified = postgres.qualified(index) if index in _mail_indexes().values() else common._table(index)
            query = f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM {table} WHERE {predicate}"
            current = conn.execute(query).fetchone()["QUERY PLAN"][0]["Plan"]
            with conn.transaction(force_rollback=True):
                conn.execute(f"DROP INDEX {qualified}")
                old = conn.execute(query).fetchone()["QUERY PLAN"][0]["Plan"]
            measured[index] = {
                "used": index in str(current),
                "rows": (old["Actual Rows"], current["Actual Rows"]),
                "blocks": tuple(row["Shared Hit Blocks"] + row["Shared Read Blocks"] for row in (old, current)),
            }
        logging.getLogger(__name__).info("批次索引对照（每表 1600 行，读块依次为无索引和有索引）%s", measured)
        return measured
