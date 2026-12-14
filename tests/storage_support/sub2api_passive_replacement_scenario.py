"""持有旧 Job 行锁期间执行对账，独立返回执行结果。"""
from core.storage import postgres, sub2api as store
from tests.storage_support.isolation import require_isolated


def locked_old_job_defers_entire_migration_database_4(old, reconcile):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table()} WHERE id=%s FOR UPDATE", (old["id"],))
        return reconcile()
