"""进程尚未使用注册仓储时，账号来源仍须与投影待办共同提交。"""
from unittest.mock import patch

from core import account_task_store, db
from core.storage import registration
from core.storage.accounts import token_writes
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import account_projection_observations as observations


class AccountPendingColdStartTests(OperationStoreFixture):
    def setUp(self):
        super().setUp()
        registration.init()
        registration.reset_ready()

    def test_session_queues_compensation_without_prior_process_readiness(self):
        account_id, _ = self._seed_pending_registration()
        with patch.object(token_writes, "_sync_session_jobs", side_effect=RuntimeError("模拟投影失败")):
            self.assertTrue(db.update_account_session("pending@example.com", "synthetic-session"))
        self.assertEqual([("account", account_id, {})], observations.pending_sources())

    def test_each_legacy_write_and_recovery_reinitializes_before_source_commit(self):
        with patch.object(account_task_store, "_sync_operation_task", return_value=False):
            task = account_task_store.create_task(
                task_type="plan_check", account_id=None, email="cold@example.test", trigger="test",
            )
            registration.reset_ready()
            account_task_store.start_task(task)
            registration.reset_ready()
            account_task_store.append_event(task, stage="plan_check", message="合成检查进度")
            registration.reset_ready()
            account_task_store.finish_task(task, status="failed", message="合成失败")
            registration.reset_ready()
            second = account_task_store.create_task(
                task_type="plan_check", account_id=None, email="recover@example.test", trigger="test",
            )
            registration.reset_ready()
            self.assertEqual(1, account_task_store.recover_interrupted())
        self.assertEqual(
            [("legacy_task", task, {})] * 4 + [("legacy_task", second, {})] * 2,
            observations.pending_sources(),
        )

    def test_independent_projection_schema_does_not_initialize_business_pending(self):
        self._seed_pending_registration()
        with patch("core.storage.operations.common._schema_name", return_value="test_independent_projection"), \
                patch.object(registration, "init", side_effect=AssertionError("不能初始化其他域")), \
                patch.object(token_writes, "_sync_session_jobs"):
            self.assertTrue(db.update_account_session("pending@example.com", "synthetic-session"))
            with patch.object(account_task_store, "_sync_operation_task", return_value=False):
                account_task_store.create_task(
                    task_type="plan_check", account_id=None, email="isolated@example.test", trigger="test",
                )
        self.assertEqual([], observations.pending_sources())
