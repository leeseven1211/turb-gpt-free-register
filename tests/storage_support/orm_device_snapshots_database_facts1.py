"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres as pg
from tests.storage.test_query_efficiency import _QueryCounter
from tests.storage_support.isolation import require_isolated


def existing_schema_maps_without_automatic_ddl_facts_1(case_account_id, case_email):
    from core.storage.accounts import device_snapshots as case_store

    require_isolated()
    with pg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SET TRANSACTION READ ONLY")
        with _QueryCounter() as count:
            loaded = case_store.load_registration_snapshot(case_account_id, case_email, conn=conn)
        observed_1 = count.count
        observed_2 = loaded
    return observed_1, observed_2
