"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage import postgres, sub2api as store
from tests.storage_support.isolation import require_isolated


def disconnect_clears_exact_associations_and_retains_history_database_3(
    fixtureaccount_id,
    fixturebackend,
    fixturecredential_id,
    fixtureemail,
    fixturefilename,
    fixturegeneration,
):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {store._table()} (filename,backend,target_key,remote_account_id,account_id,credential_id,email,generation) VALUES (%s,%s,318,318,%s,%s,%s,%s)",
            (
                fixturefilename,
                fixturebackend,
                fixtureaccount_id,
                fixturecredential_id,
                fixtureemail,
                fixturegeneration,
            ),
        )
