"""CrossTableTransactionTests 的分组测试；原测试类保留收集身份和生命周期。"""

from tests.storage_support import record_transaction_probes as probes
from tests.storage_support import record_store_row_facts2


class CrossTableTransactionTestsCases1:
    def test_account_and_pool_commit_together(self):
        probes.commit_account_and_pool()

        self.assertIsNotNone(record_store_row_facts2.account_and_pool_commit_together_get_row_by_48())
        pool = record_store_row_facts2.account_and_pool_commit_together_get_row_by_47()
        self.assertEqual(pool["status"], "used")

    def test_failure_rolls_back_both_tables(self):
        """旧实现是两次独立写文件，中间失败会留下"账号建了但邮箱没标记 used"。"""
        with self.assertRaises(Exception):
            with probes.rollback_account_and_pool():
                raise RuntimeError("模拟中途失败")

        self.assertIsNone(record_store_row_facts2.failure_rolls_back_both_tables_get_row_by_49())
        self.assertIsNone(record_store_row_facts2.failure_rolls_back_both_tables_get_row_by_50())
