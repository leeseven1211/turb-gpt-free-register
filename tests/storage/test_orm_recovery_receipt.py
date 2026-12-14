"""恢复精确回执读取：同一连接、六字段匹配、单语句和mapper。"""
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.storage_support.orm_recovery_receipts import receipt_transaction
from tests.support_pg import PostgresTestCase


class RecoveryReceiptORMTests(PostgresTestCase):
    def test_exact_receipt_uses_all_identity_fields_and_one_mapped_select(self):
        with receipt_transaction() as work:
            ticket, identity = work.seed()
            with mapped_operations() as mapped, query_count() as queries:
                row = work.exact(ticket)
            self.assertEqual(row, {"id": identity})
            self.assertEqual(queries.count, 1)
            self.assertEqual(mapped["select"], ["operation_settlement_receipts"])
            for key in ticket:
                changed = {**ticket, key: 902 if key == "run_id" else "another-identity"}
                with self.subTest(field=key):
                    self.assertIsNone(work.exact(changed))
