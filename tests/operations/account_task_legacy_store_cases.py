"""历史账号任务事件与启动恢复回归。"""
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
from core import account_task_store
from core.storage import postgres as postgres_store
from core.operations import run_log as task_run_log, task_gateway
from core.storage.operations import projection
from tests.support_pg import drop_schema
from tests.storage_support.operations_account_facts import last_diagnostic_event, seed_diagnostic_task, seed_legacy_batch
from tests.storage_support.orm_rows import query_count


class AccountTaskStoreTests(unittest.TestCase):
    def setUp(self):
        if not os.getenv("DATABASE_URL"):
            self.skipTest("需要本机 PostgreSQL DATABASE_URL")
        self.tempdir = tempfile.TemporaryDirectory()
        self.task_log_root_patch = patch.object(task_run_log, "_LOG_ROOT", Path(self.tempdir.name))
        self.task_log_tasks_patch = patch.object(task_run_log, "_TASK_LOG_ROOT", Path(self.tempdir.name) / "tasks")
        self.task_log_root_patch.start()
        self.task_log_tasks_patch.start()
        self.schema = f"test_account_tasks_{uuid.uuid4().hex[:12]}"
        # Recovery consults durable permits in the same deployment schema.
        # Isolate both models, rather than redirecting only the legacy alias.
        schema_env = patch.dict(os.environ, {"TURB_DB_SCHEMA": self.schema, "OPERATION_TASK_DB_SCHEMA": self.schema})
        schema_env.start()
        self.addCleanup(schema_env.stop)
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.schema_patch.start()
        self.ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self.ready_patch.start()
        self.url_patch = patch.object(postgres_store, "database_url", return_value=os.environ["DATABASE_URL"])
        self.url_patch.start()
        self.enabled_patch = patch.object(postgres_store, "enabled", return_value=True)
        self.enabled_patch.start()

    def tearDown(self):
        try:
            drop_schema(self.schema)
        finally:
            self.enabled_patch.stop()
            self.url_patch.stop()
            self.ready_patch.stop()
            self.schema_patch.stop()
            self.task_log_tasks_patch.stop()
            self.task_log_root_patch.stop()
        self.tempdir.cleanup()

    def test_task_events_are_persisted_and_credentials_are_redacted(self):
        batch_id = seed_legacy_batch(action_type="live_check", trigger="manual_bulk")
        task_id = account_task_store.create_task(
            task_type="live_check",
            account_id=7,
            email="a@example.com",
            trigger="manual_bulk",
            batch_id=batch_id,
        )
        account_task_store.start_task(task_id)
        account_task_store.append_event(
            task_id,
            stage="probe",
            message="probe complete",
            detail={"access_token": "secret", "token_expires_at": "2026-08-20T00:00:00Z"},
        )
        account_task_store.finish_task(
            task_id,
            status="success",
            message="done",
            result_summary={"ok": True, "refresh_token": "secret"},
            route={"proxy_used": "http://user:pass@1.2.3.4:8080", "network_route": "proxy"},
        )

        task = account_task_store.get_task(task_id)
        self.assertEqual(batch_id, task["batch_id"])
        self.assertEqual("success", task["status"])
        self.assertEqual("http://***@1.2.3.4:8080", task["proxy_used"])
        self.assertNotIn("refresh_token", task["result_summary"])
        probe = next(event for event in task["events"] if event["stage"] == "probe")
        self.assertNotIn("access_token", probe["detail"])
        self.assertEqual("2026-08-20T00:00:00Z", probe["detail"]["token_expires_at"])
        self.assertEqual("note.info", probe["event_type"])
        self.assertTrue(Path(task["log_file"]).exists())
        self.assertNotIn("secret", Path(task["log_file"]).read_text(encoding="utf-8"))

    def test_recover_marks_running_tasks_interrupted(self):
        task_id = account_task_store.create_task(
            task_type="plan_check", account_id=1, email="a@example.com", trigger="manual"
        )
        account_task_store.start_task(task_id)
        self.assertEqual(1, account_task_store.recover_interrupted())
        self.assertEqual("interrupted", account_task_store.get_task(task_id)["status"])

    def test_finish_forwards_only_diagnostic_to_canonical_projection(self):
        task_id = seed_diagnostic_task()
        summary = {"cause_code": "account_action_request_unknown"}
        diagnostic = {"actions": [{"operation": "mfa_activate", "submission": "not_submitted"}]}
        with patch.object(task_run_log, "append") as append_log, patch.object(projection, "sync_account_task") as sync:
            account_task_store.finish_task(
                task_id, status="failed", message="账号配置重试失败", error="原激活待确认",
                result_summary=summary, diagnostic=diagnostic,
            )
        self.assertEqual(summary, last_diagnostic_event(task_id)["detail"])
        self.assertEqual(summary, account_task_store.get_task(task_id)["result_summary"])
        self.assertEqual(summary, append_log.call_args.kwargs["fields"])
        sync.assert_called_once_with(task_id, diagnostic=diagnostic)

    def test_stage_only_returns_persisted_event_uuid_on_request(self):
        task_id = seed_diagnostic_task()
        for return_event_ref in (False, True):
            with (
                self.subTest(return_event_ref=return_event_ref),
                patch.object(account_task_store, "_sync_operation_task") as sync,
                patch.object(task_run_log, "append") as append_log,
                query_count() as queries,
            ):
                options = {"return_event_ref": True} if return_event_ref else {}
                event = task_gateway.append_event(
                    task_id, stage="network", state="success", message="已分配线路", **options,
                )
                self.assertEqual(queries.count, 2)
                sync.assert_called_once_with(task_id)
                source_id = last_diagnostic_event(task_id)["id"]
                expected_uuid = uuid.uuid5(uuid.NAMESPACE_URL, f"turb-console:event:account_action_events:{source_id}").hex
                self.assertEqual(expected_uuid, append_log.call_args.kwargs["event_uuid"])
                self.assertEqual({"event_uuid": expected_uuid} if return_event_ref else None, event)
