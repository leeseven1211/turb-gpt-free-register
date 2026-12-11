"""真实 PostgreSQL 优惠投影用例的样本与读取助手。"""

from core.storage import records as rs
from tests.support_pg import PostgresTestCase


_PLUS_OFFER = {
    "plan": "plus", "kind": "discount", "eligible": True,
    "discount_percentage": 50, "duration_num_periods": 1, "duration_period": "month",
}


class PromotionOfferFixture(PostgresTestCase):
    def _offers(self, account_id, *, conn=None):
        if conn is None:
            with rs._connect() as own:
                return self._offers(account_id, conn=own)
        table = rs.postgres_store.qualified("account_promotion_offers")
        with conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s) AS relation", (table,))
            self.assertIsNotNone(cur.fetchone()["relation"], "缺少账号优惠投影表")
            cur.execute(
                f"SELECT *, xmin::text AS row_version FROM {table} "
                "WHERE account_id = %s ORDER BY country, offer_key",
                (account_id,),
            )
            return cur.fetchall()
