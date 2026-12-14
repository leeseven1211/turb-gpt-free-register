"""操作 schema 与原生任务接口契约。"""
import json
from unittest.mock import patch
from core import account_task_store, db, operation_task_store
from core.storage import records as record_store
from core.storage.operations import schema as operation_schema
from core.storage.operations import settlements
from core.storage import registration
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import record_fixtures


class OperationSchemaMigrationTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        operation_task_store.reset_ready()
        operation_task_store.init()

    def test_new_process_reuses_migration_for_same_settlement_domain(self):
        new_account_id = record_fixtures.create_account({"email": "new@example.test"})
        self.assertIsNone(record_fixtures.snapshot_account(new_account_id)["codex_execution_status"])
        with (
            patch.object(operation_schema, "_READY_KEY", ""),
            patch.object(settlements, "initialize_schema", wraps=settlements.initialize_schema) as initialize,
        ):
            operation_task_store.init()
            initialize.assert_not_called()
        account = record_fixtures.snapshot_account(new_account_id)
        self.assertEqual(account["codex_execution_status"], "empty")
        self.assertEqual(account["codex_credential_state"], "none")

    def test_explicit_reset_rechecks_operation_schema(self):
        with patch.object(settlements, "initialize_schema", wraps=settlements.initialize_schema) as initialize:
            operation_task_store.reset_ready()
            operation_task_store.init()
            initialize.assert_called_once()


class OperationTaskStoreTests(OperationStoreFixture):
    def test_incremental_event_and_run_log_api_use_explicit_contract(self):
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=909, email="runtime-log@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        note = operation_task_store.append_runtime_event(
            run_id,
            stage="preflight",
            message="预检说明，不改变阶段状态",
        )
        self.assertEqual("note.info", note["event_type"])
        self.assertEqual("queued", operation_task_store.get_task(task["id"], include_events=False)["current_stage"])
        operation_task_store.append_runtime_event(
            run_id,
            stage="network",
            state="success",
            message="网络线路已就绪",
            detail={"access_token": "never-store-this", "network_route": "proxy"},
        )

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        detail = client.get(f"/api/operations/{task['id']}?include_events=0")
        events = client.get(f"/api/operations/{task['id']}/runs/{run_id}/events?limit=20")
        logs = client.get(f"/api/operations/{task['id']}/runs/{run_id}/logs?limit=20")

        self.assertEqual([], detail.get_json()["task"]["events"])
        event_items = events.get_json()["items"]
        self.assertEqual("stage.success", event_items[-1]["event_type"])
        self.assertEqual("success", event_items[-1]["detail"]["step_state"])
        self.assertTrue(event_items[-1]["has_detail"])
        self.assertNotIn("never-store-this", json.dumps(event_items))
        log_payload = logs.get_json()
        self.assertTrue(log_payload["available"])
        self.assertTrue(any(item.get("event_type") == "stage.success" for item in log_payload["items"]))
        self.assertNotIn("never-store-this", json.dumps(log_payload))

    def test_native_submission_key_is_idempotent(self):
        first = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=None, email="idempotent@example.com",
            trigger="test", idempotency_key="request-123",
        )
        second = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=None, email="idempotent@example.com",
            trigger="retry-of-http-request", idempotency_key="request-123",
        )
        self.assertEqual(int(first["id"]), int(second["id"]))
        self.assertEqual(int(first["run"]["id"]), int(second["run"]["id"]))
        self.assertTrue(second["idempotent"])
        self.assertEqual(1, len(operation_task_store.get_task(int(first["id"]))["runs"]))

    def test_new_session_advances_checkpoint_and_unified_target(self):
        account_id, _job_id = self._seed_pending_registration()
        operation_task_store.reconcile_all()

        self.assertTrue(db.update_account_session(
            "pending@example.com", "fresh-session-token", expires_at="2026-09-01T00:00:00Z",
        ))

        account = db.get_account(account_id)
        extra = json.loads(account["extra_json"])
        self.assertEqual("fresh-session-token", account["access_token"])
        self.assertEqual("registered", extra["registration_checkpoint"])
        rows = operation_task_store.list_tasks(page_size=20, q=str(account_id))["items"]
        registration = next(item for item in rows if item["task_type"] == "registration")
        self.assertEqual("account_available", registration["target_status"])
        self.assertNotEqual("registration_resume", (registration["next_actions"] or [{}])[0].get("action"))

    def test_unified_api_returns_runs_events_and_server_actions(self):
        _account_id, _job_id = self._seed_pending_registration()
        operation_task_store.reconcile_all()
        task = operation_task_store.list_tasks(page_size=10, task_type="registration")["items"][0]

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        response = client.get("/api/operations?page_size=10")
        detail = client.get(f"/api/operations/{task['id']}")

        self.assertEqual(200, response.status_code)
        self.assertEqual(1, response.get_json()["total"])
        self.assertEqual(200, detail.status_code)
        payload = detail.get_json()["task"]
        self.assertEqual("registration", payload["task_type"])
        self.assertEqual(1, len(payload["runs"]))
        self.assertTrue(payload["events"])
        self.assertTrue(payload["flow"])
        self.assertNotIn("never-expose-this", json.dumps(payload, ensure_ascii=False))

    def test_run_progress_api_is_scoped_to_selected_run_and_independent_of_timeline_page(self):
        task = operation_task_store.create_runtime_task(
            task_type="password_setup",
            account_id=701,
            email="progress-run@example.com",
            trigger="test",
        )
        first_run_id = int(task["run"]["id"])
        operation_task_store.append_runtime_event(
            first_run_id, stage="network", state="success", message="第一 Run 网络就绪",
        )
        operation_task_store.finish_run(first_run_id, status="failed", message="第一 Run 失败")

        second = operation_task_store.retry_runtime_task(int(task["id"]), trigger="manual_retry")
        second_run_id = int(second["id"])
        for stage, state in (
            ("network", "success"),
            ("browser", "running"),
            ("login", "running"),
            ("email_otp", "running"),
            ("login_password", "running"),
        ):
            operation_task_store.append_runtime_event(
                second_run_id, stage=stage, state=state, message=f"第二 Run {stage}",
            )

        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        progress = client.get(
            f"/api/operations/{task['id']}/runs/{second_run_id}/progress",
        )
        detail = client.get(f"/api/operations/{task['id']}?include_events=0")
        timeline = client.get(
            f"/api/operations/{task['id']}/runs/{second_run_id}/events?limit=1",
        )

        self.assertEqual(200, progress.status_code)
        snapshot = progress.get_json()["progress"]
        self.assertEqual(second_run_id, snapshot["run_id"])
        self.assertEqual(
            ["network", "browser", "authenticate", "set_password", "result"],
            [item["id"] for item in snapshot["main_steps"]],
        )
        self.assertEqual("set_password", snapshot["current"]["step_id"])
        self.assertEqual([], detail.get_json()["task"]["events"])
        self.assertEqual(200, timeline.status_code)
        self.assertEqual(1, len(timeline.get_json()["items"]))

        other = operation_task_store.create_runtime_task(
            task_type="password_setup",
            account_id=702,
            email="other-progress-run@example.com",
            trigger="test",
        )
        denied = client.get(
            f"/api/operations/{other['id']}/runs/{second_run_id}/progress",
        )
        missing = client.get(
            f"/api/operations/{task['id']}/runs/999999999/progress",
        )
        self.assertEqual(404, denied.status_code)
        self.assertEqual(404, missing.status_code)
