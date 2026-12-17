"""任务实体迁移的真实 mapper、SQL 次数及事务回滚约束。"""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.storage.operations import legacy_task_store as legacy, schema, store
from tests.storage_support.orm_manifest_work import manifest_transaction
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class OperationEntityORMTests(PostgresTestCase):
    def setUp(self):
        from core.operations import run_log
        self.enterContext(patch.object(legacy, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy, "_READY_KEY", ""))
        self.enterContext(patch.object(legacy, "_sync_operation_task"))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        schema.init_operation_schema()
        legacy.init()
        # 方言冷启动探测不计入热路径，初始化只借当前隔离连接。
        legacy.get_task(0)

    def test_same_domain_create_counts_pending_write_and_confirmation(self):
        from core.storage import registration
        from tests.storage_support.account_projection_observations import pending_sources

        # 首次迁移不计入热路径。源事务写任务、事件和待办，投影成功后单独确认。
        registration.init()
        with (patch.object(legacy, "_sync_operation_task", return_value=True) as sync,
              mapped_operations() as mapped, query_count() as queries):
            task_id = legacy.create_task(task_type="plan_check", account_id=None,
                                         email="orm@example.test", trigger="test")
        sync.assert_called_once_with(task_id)
        self.assertEqual(queries.count, 4)
        self.assertEqual(mapped["write"], [
            "account_action_tasks", "account_action_events",
            "registration_projection_pending", "registration_projection_pending",
        ])
        self.assertEqual(pending_sources(), [])

    def test_legacy_crud_uses_mappers_and_keeps_statement_counts(self):
        # 独立投影域不写业务待办，任务和事件仍严格两条写入。
        self.enterContext(patch.dict(os.environ, OPERATION_TASK_DB_SCHEMA=self.schema + "_compat"))
        with mapped_operations() as mapped, query_count() as queries:
            task_id = legacy.create_task(task_type="plan_check", account_id=None,
                                         email="orm@example.test", trigger="test")
        self.assertEqual(queries.count, 2)
        self.assertEqual(mapped["write"], ["account_action_tasks", "account_action_events"])
        with mapped_operations() as mapped, query_count() as queries:
            detail = legacy.get_task(task_id)
        self.assertEqual(queries.count, 2)
        self.assertEqual(mapped["select"], ["account_action_tasks", "account_action_events"])
        self.assertEqual(detail["events"][0]["detail"], {})
        with (
            patch.object(legacy, "_READY_KEY", ""),
            patch.object(legacy, "init", side_effect=AssertionError("只读日志不应初始化仓储")),
            mapped_operations() as mapped,
            query_count() as queries,
        ):
            log_file = legacy.get_task_log_file(task_id)
        self.assertEqual(queries.count, 1)
        self.assertEqual(mapped["select"], ["account_action_tasks"])
        self.assertTrue(log_file)
        self.assertEqual(log_file, detail["log_file"])
        self.assertIsNone(legacy.get_task_log_file(0))
        legacy.start_task(task_id)
        legacy.finish_task(task_id, status="success", message="完成", result_summary={"ok": True})
        detail = legacy.get_task(task_id)
        self.assertEqual(detail["result_summary"], {"ok": True})
        self.assertEqual([event["event_type"] for event in detail["events"]],
                         ["run.queued", "run.running", "run.success"])

    def test_manifest_uses_mapper_and_external_savepoint_owns_rollback(self):
        payload = {"batch_key": "orm-manifest", "entries": []}
        with manifest_transaction() as work:
            with self.assertRaisesRegex(ValueError, "外层回滚"):
                with work.savepoint(), mapped_operations() as mapped, query_count() as queries:
                    saved, replay = work.save(payload)
                    self.assertFalse(replay)
                    self.assertEqual(queries.count, 2)
                    self.assertEqual(mapped["write"], ["operation_diagnostic_manifests"])
                    work.attach(saved["id"], command_id=17, task_id=None)
                    self.assertEqual(work.get(saved["id"])["command_id"], 17)
                    raise ValueError("外层回滚")
            self.assertIsNone(work.find(payload["batch_key"]))

    def test_team_batch_items_do_not_match_an_unrelated_batch(self):
        from tests.storage_support.orm_manifest_work import link_batch_item

        first_batch = store.create_runtime_batch(batch_type="orm_team", title="第一批", requested_count=1)
        second_batch = store.create_runtime_batch(batch_type="orm_team", title="第二批", requested_count=1)
        third_batch = store.create_runtime_batch(batch_type="orm_team", title="无关批", requested_count=1)
        one = store.create_runtime_task(task_type="orm_team", account_id=None, email="one@example.test", team_id=41,
                                        batch_id=first_batch["id"])
        two = store.create_runtime_task(task_type="orm_team", account_id=None, email="two@example.test", team_id=42,
                                        batch_id=second_batch["id"])
        link_batch_item(batch_id=second_batch["id"], task_id=one["id"], run_id=one["run"]["id"])
        visible = {batch["id"] for batch in store.list_batches(team_id=41)}
        self.assertEqual(visible, {first_batch["id"], second_batch["id"]})
        self.assertNotIn(third_batch["id"], visible)
        self.assertEqual({batch["id"] for batch in store.list_batches(team_id=999)}, set())
