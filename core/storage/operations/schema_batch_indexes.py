"""任务 v8 的事实映射索引与队列唯一键校验，沿用任务域迁移事务。"""
from core.storage.operations import common


def ensure(cur):
    # 事实映射按 Attempt 查 Task，归档和级联外键检查按 Run 反查批次明细。
    for name, table, column in (
        ("idx_operation_tasks_attempt_id", "operation_tasks", "attempt_id"),
        ("idx_operation_batch_items_run", "operation_batch_items", "run_id"),
    ):
        cur.execute(f"CREATE INDEX IF NOT EXISTS {common._quote(name)} "
                    f"ON {common._table(table)} ({common._quote(column)})")
        cur.execute("""
            SELECT 1 FROM pg_index i
            JOIN pg_class c ON c.oid=i.indexrelid
            JOIN pg_am am ON am.oid=c.relam
            JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=i.indkey[0]
            JOIN pg_opclass op ON op.oid=i.indclass[0]
            WHERE i.indexrelid=to_regclass(%s) AND i.indrelid=to_regclass(%s)
              AND a.attname=%s AND NOT a.attisdropped
              AND am.amname='btree' AND NOT i.indisunique AND NOT i.indisexclusion
              AND i.indisvalid AND i.indisready AND i.indislive AND i.indpred IS NULL
              AND i.indnatts=1 AND i.indnkeyatts=1 AND i.indoption[0]=0
              AND op.opcnamespace='pg_catalog'::regnamespace AND op.opcname='int8_ops'
        """, (common._table(name), common._table(table), column))
        if not cur.fetchone():
            raise RuntimeError(f"任务索引 {name} 的定义或状态不符合预期")
    _ensure_queue_identity(cur)


def _queue_keys(cur):
    """只接受单列、完整且立即生效的默认 bigint 唯一键。"""
    cur.execute("""
        SELECT c.relname, con.oid IS NOT NULL AS constrained,
               i.indisreplident OR i.indisclustered OR c.reloptions IS NOT NULL
               OR EXISTS (SELECT 1 FROM pg_depend d
                          WHERE d.refclassid='pg_class'::regclass AND d.refobjid=c.oid)
               OR EXISTS (SELECT 1 FROM pg_depend d
                          WHERE d.classid='pg_class'::regclass AND d.objid=c.oid
                          AND d.deptype IN ('i','e','P','S')) AS protected
        FROM pg_index i
        JOIN pg_class c ON c.oid=i.indexrelid
        JOIN pg_am am ON am.oid=c.relam
        JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=i.indkey[0]
        JOIN pg_opclass op ON op.oid=i.indclass[0]
        LEFT JOIN pg_constraint con ON con.conindid=c.oid AND con.conrelid=i.indrelid
                                  AND con.contype IN ('u','p') AND con.convalidated
        WHERE i.indrelid=to_regclass(%s) AND a.attname='batch_id' AND NOT a.attisdropped
          AND c.relkind='i' AND am.amname='btree' AND i.indisunique AND i.indimmediate
          AND i.indisvalid AND i.indisready AND i.indislive AND NOT i.indisexclusion
          AND i.indpred IS NULL AND i.indnatts=1 AND i.indnkeyatts=1 AND i.indoption[0]=0
          AND op.opcnamespace='pg_catalog'::regnamespace AND op.opcname='int8_ops'
          AND NOT COALESCE((to_jsonb(i)->>'indnullsnotdistinct')::boolean, false)
    """, (common._table("operation_projection_queue"),))
    return cur.fetchall()


def _redundant(keys):
    return any(key["constrained"] for key in keys) and any(
        key["relname"] == "uq_operation_projection_queue_batch"
        and not key["constrained"] and not key["protected"] for key in keys
    )


def _ensure_queue_identity(cur):
    keys = _queue_keys(cur)
    queue = common._table("operation_projection_queue")
    if not keys:
        # 旧表只有独立唯一索引时继续沿用，完全缺失时才补建。
        cur.execute(f"CREATE UNIQUE INDEX uq_operation_projection_queue_batch ON {queue} (batch_id)")
    elif _redundant(keys):
        # 与并行 DDL 串行，在独占锁内重查依赖，禁止级联删除。
        cur.execute(f"LOCK TABLE {queue} IN ACCESS EXCLUSIVE MODE NOWAIT")
        if _redundant(_queue_keys(cur)):
            cur.execute(f"DROP INDEX {common._table('uq_operation_projection_queue_batch')} RESTRICT")
