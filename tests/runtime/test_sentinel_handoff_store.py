"""Product Sentinel 仓储回归只使用离线事务替身。"""
from __future__ import annotations

import unittest
from unittest.mock import Mock

from tests.storage_support.sentinel_handoff_store import SentinelStoreFixture


class SentinelStoreTests(SentinelStoreFixture):
    def test_invalid_key_rejected_before_any_storage_access(self):
        for key in ("../cache", "", "g" * 64, None):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.store.active_check(key)
        self.assertEqual([], self.conn.queries)

    def test_request_holds_cache_lock_and_commits_task_run_on_same_connection(self):
        seen = []
        def create(work):
            seen.append(work)
            for name in ("cursor", "execute", "transaction", "connection", "call"):
                self.assertFalse(hasattr(work, name))
            self.assert_retry_uses_original_transaction(work)
            return {"accepted": True, "task_id": 5, "run_id": 9, "status": "queued"}
        result = self.store.request_check(self.key, create=create)
        self.assertEqual((5, 9), (result["task_id"], result["run_id"]))
        self.assertEqual("commit", self.conn.events[-1])
        sql, args = self.conn.queries[0]
        self.assertIn("operation_runs", sql)
        self.assertIn("operation_tasks", sql)
        self.assertIn("sentinel_maintenance_check", args)
        self.assertIn(self.key, args)
        self.assertIn("cache_key", args)
        self.assertIn(["queued", "running", "cancelling", "settling", "stopping", "waiting"], args)
        with self.assertRaisesRegex(RuntimeError, "已退出"):
            seen[0].retry_runtime_task(5)

    def test_existing_active_run_is_reused_without_invoking_submission(self):
        self.conn.active = {"task_id": 5, "run_id": 9, "status": "waiting"}
        create = Mock(side_effect=AssertionError("must reuse existing task/run"))
        result = self.store.request_check(self.key, create=create)
        self.assertEqual({"accepted": True, "reused": True, "task_id": 5, "run_id": 9, "status": "waiting"}, result)
        create.assert_not_called()

    def test_failed_acceptance_rolls_back_instead_of_acknowledging(self):
        with self.assertRaisesRegex(RuntimeError, "sentinel_request_not_accepted"):
            self.store.request_check(self.key, create=lambda work: {"accepted": False})
        self.assertEqual("rollback", self.conn.events[-1])

    def test_status_query_does_not_acquire_execution_or_cache_lock(self):
        self.conn.active = {"task_id": 5, "run_id": 9, "status": "queued"}
        self.assertEqual(self.conn.active, self.store.active_check(self.key))
        self.assertEqual(["begin", "commit"], self.conn.events)

    def test_first_web_read_initializes_schema_before_queue_query(self):
        self.read_after_schema_initialization()


if __name__ == "__main__":
    unittest.main(verbosity=2)
