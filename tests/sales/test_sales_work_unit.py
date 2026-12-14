"""销售工作单元的原子回滚、逐项保存点与越界使用保护。"""
from core.sales import jobs, runtime, store
from core.storage.operations import sales_queries, store as operations
from core.storage.sales.work_unit import sales_scope
from tests.support_pg import PostgresTestCase


class SalesWorkUnitTests(PostgresTestCase):
    def setUp(self):
        super().setUp()
        store.init()
        operations.init()
        runtime.register_handler()

    def _shop(self, name):
        return {"name": name, "enabled": True, "owner_id": "test-sales"}

    def test_scope_rolls_back_shop_and_durable_request_together(self):
        with self.assertRaisesRegex(RuntimeError, "异常注入"):
            with sales_scope() as work:
                work.save_shop(self._shop("待回滚"))
                submitted = jobs.submit({"action": "sync"}, conn=work, source_id="test-sales-rollback")
                self.assertTrue(submitted["accepted"])
                self.assertIsNotNone(work.read_request(jobs.SOURCE_SYSTEM, "test-sales-rollback"))
                raise RuntimeError("异常注入")
        self.assertEqual([], store.list_shops())
        self.assertEqual([], sales_queries.list_sales_job_rows(jobs.TASK_TYPE, jobs.SOURCE_SYSTEM, limit=10))

    def test_failed_item_savepoint_keeps_prior_success_and_accepts_next_item(self):
        with sales_scope() as work:
            work.save_shop(self._shop("成功前项"))
            with self.assertRaisesRegex(ValueError, "单项失败"):
                with work.savepoint():
                    work.save_shop(self._shop("失败中项"))
                    raise ValueError("单项失败")
            work.save_shop(self._shop("成功后项"))
        self.assertEqual(["成功前项", "成功后项"], [row["name"] for row in store.list_shops()])

    def test_work_exposes_no_raw_handle_and_expires_at_scope_exit(self):
        with sales_scope() as work:
            for name in ("execute", "cursor", "commit", "rollback", "transaction", "connection", "conn", "call"):
                self.assertFalse(hasattr(work, name), name)
        with self.assertRaisesRegex(RuntimeError, "已离开事务范围"):
            work.get_shop(1)
