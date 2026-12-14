"""销售测试专用的运行状态与事务回滚；仅使用隔离数据。"""

from core.sales import store
from core.sales import store
from core.storage.sales import db as sales_db
from core.storage import records
from tests.storage_support.isolation import require_isolated


def mark_latest_sync_stopping():
    require_isolated()
    with records.transaction() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {sales_db._table('operation_runs')} SET status='stopping' "
            "WHERE task_id=(SELECT id FROM "
            f"{sales_db._table('operation_tasks')} WHERE task_type=%s ORDER BY id DESC LIMIT 1)",
            ("sales_sync",),
        )


def reconcile_inventory_then_fail(item_id, request, observations):
    require_isolated()
    with records.transaction() as conn:
        result = store.reconcile_inventory_target(item_id, **request, conn=conn)
        observations.append(result["product_id"])
        raise RuntimeError("回滚维护事务")


def bound_products_in_transaction(shop_id):
    require_isolated()
    with records.transaction() as conn:
        return store.bound_product_ids(shop_id, conn=conn)
