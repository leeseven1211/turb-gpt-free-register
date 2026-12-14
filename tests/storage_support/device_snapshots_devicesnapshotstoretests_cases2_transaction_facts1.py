"""固定 SQL 场景，只回传已加载的观测值。"""

from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def caller_first_write_initializes_in_the_same_transaction_facts_1():
    require_isolated()
    with pg.connect() as conn, conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {pg.qualified('account_device_snapshots')}")
