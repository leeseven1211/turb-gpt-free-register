"""固定 SQL 的独立观测；断言与预期仍在账号测试。"""
from core.storage import records as store
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def collection_projection_preserves_history_restoration_and_codex_facts_observations_12():
    require_isolated()
    with store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f'SELECT deactivated FROM {store._qualified(store.ACCOUNTS)} WHERE id=1')
        observed_1 = cur.fetchone()['deactivated']
    return observed_1


def hme_relocks_with_global_anchor_without_rolling_back_the_callers_transaction_observations_10():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT account_id FROM {common._table('operation_runs')}")
        observed_1 = cur.fetchone()['account_id']
    return observed_1


def large_acceptance_bounds_sql_payloads_and_notifies_only_after_commit_observations_9():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {common._table('operation_runs')} WHERE task_id IS NOT NULL")
        observed_1 = cur.fetchone()['n']
    return observed_1
