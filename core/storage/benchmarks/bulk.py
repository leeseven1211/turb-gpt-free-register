"""批量任务合成建数与样本终态操作。"""
from core.storage import postgres
from core.storage.accounts import credentials

from .isolation import require_isolated


def seed_accounts(count):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('registered_accounts')}
            (email,created_at,updated_at,archived,email_source,current_plan_type,plan_check_status,plan_check_ok,
             plus_promo_kind,data)
            SELECT 'bulk-benchmark-'||n||'@example.test','2026-10-15T12:00:00','2026-10-15T12:00:00',false,
              'synthetic','free','success',true,'none','{{}}'::jsonb
            FROM generate_series(1,%s) n RETURNING id""", (count,))
        ids = [row[0] for row in cur.fetchall()]
        # 建数不计入被测操作耗时；通过真实仓储触发换代和元数据约束。
        for account_id in ids:
            if not credentials.save_session(account_id, 'synthetic', conn=conn):
                raise RuntimeError('合成账号凭据初始化失败')
    return ids


def analyze():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        for name in ("registered_accounts", "operation_tasks", "operation_runs"):
            cur.execute("ANALYZE " + postgres.qualified(name))


def finish_batch(batch_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_runs')} SET status='success' WHERE batch_id=%s", (batch_id,))


def initialize():
    require_isolated()
    from core.storage import records
    from core.storage.operations import bulk
    records.init()
    bulk.init()


def freeze_query_selection(selection_id, query_spec, settings):
    """基准仍编译同一账号查询和执行同一预检；SQL 与原始事务留在存储层。"""
    require_isolated()
    from core.accounts.query import compile_query
    from core.bulk_operations import adapters
    from core.storage.operations import bulk
    where, params = compile_query(query_spec)
    def preflight(targets, conn):
        return adapters.preflight_many(targets, operation_key="plan_check", settings=settings, conn=conn)
    return bulk.freeze_selection(selection_id, where_sql=where, params=params, preflight=preflight,
                                 preflight_identity_only=True)


def freeze_ids_selection(selection_id):
    require_isolated()
    from core.storage.operations import bulk
    return bulk.freeze_selection(selection_id)


def materialize_targets(batch_id, *, limit):
    require_isolated()
    from core.storage.operations import bulk
    return bulk.materialize_targets(batch_id, limit=limit)
