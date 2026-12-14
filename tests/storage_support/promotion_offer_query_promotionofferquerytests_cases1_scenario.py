"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""
from core.storage import postgres
from core.storage import records as rs
from core.storage.accounts import promotion_offers
from tests.storage_support.isolation import require_isolated


def read_offers_database_1():
    require_isolated()
    with rs._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {postgres.qualified(promotion_offers.TABLE_NAME)} "
            "ORDER BY account_id, country, offer_key",
        )
        return cur.fetchall()
