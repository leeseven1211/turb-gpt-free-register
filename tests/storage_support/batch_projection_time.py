"""隔离库批次投影的真实刷新和行版本观测。"""

from core.storage.operations import common, projection_batches, projection_account
from tests.storage_support.isolation import require_isolated


def refresh_snapshot(batch_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        projection_batches._refresh_batch(cur, batch_id)
    with common._connect() as conn:
        return conn.execute(
            f"SELECT *, xmin::text AS xmin FROM {common._table('operation_batches')} WHERE id=%s",
            (batch_id,),
        ).fetchone()


def sync_legacy_batch(*, created_at=None, completed_at=None):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        return projection_account._upsert_account_batch(cur, {
            "id": "synthetic-time", "action_type": "plan_check", "total_count": 1,
            "created_at": created_at, "completed_at": completed_at,
        })
