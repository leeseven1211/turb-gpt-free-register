"""真实 PostgreSQL 优惠投影用例的样本与读取助手。"""

from tests.storage_support import promotion_records
from tests.support_pg import PostgresTestCase


_PLUS_OFFER = {
    "plan": "plus", "kind": "discount", "eligible": True,
    "discount_percentage": 50, "duration_num_periods": 1, "duration_period": "month",
}


class PromotionOfferFixture(PostgresTestCase):
    def _offers(self, account_id, *, transaction=None):
        relation, rows = (
            promotion_records.offer_snapshot(account_id) if transaction is None
            else transaction.offer_snapshot(account_id)
        )
        self.assertIsNotNone(relation, "缺少账号优惠投影表")
        return rows
