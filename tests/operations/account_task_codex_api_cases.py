"""Codex API 任务、筛选与停止回归。"""
from pathlib import Path
from unittest.mock import patch
from core.codex import bulk_submission as codex_bulk_submission
from core.storage.operations import legacy_task_store, store as operation_store
from core.operations import task_gateway
from webui import app as webui_app
from webui.app import create_app
from tests.webui.host_source_support import rendered_script_assets
from tests.storage_support import record_fixtures


class AccountCodexApiCases:
    def test_retired_account_routes_are_not_aliases_for_operation_ids(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        for method, path in (
            ("GET", "/api/account-tasks"), ("GET", "/api/account-tasks/3"),
            ("POST", "/api/account-tasks/3/retry"),
        ):
            with self.subTest(path=path):
                self.assertEqual(404, client.open(path, method=method).status_code)
        # 旧任务表在模块加载时绑定 schema，需与本用例的统一任务表一致。
        with patch.object(legacy_task_store, "_SCHEMA", self.schema):
            operation_store.init()
            task = operation_store.create_runtime_task(task_type="live_check", account_id=None, email="", trigger="test")
            response = client.get("/api/operations?page_size=20")
        self.assertEqual(200, response.status_code)
        self.assertEqual([task["id"]], [item["id"] for item in response.get_json()["items"]])
        self.assertEqual("live_check", response.get_json()["items"][0]["task_type"])

    def test_ui_contains_unified_task_center_and_at_expiry(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        html = client.get("/", headers={"X-Auth-Code": "test-auth"}).get_data(as_text=True)
        for asset in ("css/shell.css", *rendered_script_assets(html)):
            response = client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200, asset)
                html += "\n" + response.get_data(as_text=True)
            finally:
                response.close()
        self.assertIn('data-tab="tasks"', html)
        self.assertIn('任务中心', html)
        self.assertLess(html.index('data-tab="codex"'), html.index('data-tab="tasks"'))
        self.assertLess(html.index('data-tab="tasks"'), html.index('data-tab="outlook"'))
        self.assertIn('id="accountTasksPanel"', html)
        self.assertEqual(1, html.count('id="task-center-root"'))
        self.assertIn('data-module-url="/static/task-center/task-center.js', html)
        self.assertIn('data-style-url="/static/task-center/task-center.css', html)
        self.assertNotIn('id="accountTaskLogPanel"', html)
        # 运行切换、筛选、详情标签与中文动作由 Vue 组件测试覆盖。
        self.assertNotIn('data-codex-log=', html)
        self.assertIn("function _tokenDisplayState", html)
        self.assertIn("label: '正常'", html)
        self.assertIn("label: '过期'", html)
        self.assertIn("const code = _tokenVerificationHttpStatus(r)", html)
        self.assertIn("label: `失效 · ${code || '未知'}`", html)
        self.assertIn('data-account-copy-secret="access_token"', html)
        self.assertIn("function configuredLiveCheckDriver", html)
        self.assertIn("configuredLiveCheckDriver: () => configuredLiveCheckDriver()", html)
        # Queue writes moved to the Vue action owner; the legacy entry only
        # provides saved configuration to that owner.
        action_source = (
            Path(__file__).resolve().parents[2]
            / "frontend/src/features/accounts/queuedActions.ts"
        ).read_text(encoding="utf-8")
        self.assertIn("driver: deps.configuredLiveCheckDriver()", action_source)
        self.assertIn("'/api/accounts/check-live-bulk'", action_source)
        self.assertIn("配置驱动", action_source)
        self.assertIn("实际驱动", action_source)
        self.assertIn("result.live_check_driver", action_source)
        self.assertIn("white-space:normal", html)
        self.assertIn("flex:1 1 auto; min-height:0; overflow:auto", html)


    def test_codex_retry_creates_account_task_instance(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(webui_app.codex_operation_service, "submit", return_value={
                "accepted": True, "task_id": 88, "run_id": 99,
                "account_id": 7, "email": "a@example.com", "status": "queued",
            }) as submit,
        ):
            response = client.post("/api/codex/retry", json={"email": "a@example.com"})

        self.assertEqual(202, response.status_code)
        self.assertEqual(88, response.get_json()["task_id"])
        self.assertEqual(99, response.get_json()["run_id"])
        submit.assert_called_once_with("a@example.com", trigger="manual")


    def test_codex_retry_bulk_accepts_selected_credential_filenames(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        account_id = 2**53 + 1
        record_fixtures.create_account({
            "id": account_id, "email": "a@example.com", "codex_status": "success",
        })
        record_fixtures.create_codex_credential({
            "filename": "codex-a@example.com-free.json", "email": "a@example.com",
            "content": {"email": "a@example.com", "account_id": "personal-workspace", "chatgpt_user_id": "member-a"},
        })
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(webui_app.codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(webui_app.codex_operation_service, "_deployment_unavailable", return_value=None),
            patch.object(webui_app.codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            response = client.post("/api/codex/retry-bulk", json={
                "filenames": ["codex-a@example.com-free.json"],
            })

        self.assertEqual(202, response.status_code)
        payload = response.get_json()
        self.assertEqual(1, payload["started_count"])
        started = payload["started"][0]
        self.assertEqual("codex-a@example.com-free.json", started["filename"])
        self.assertEqual(str(account_id), started["account_id"])
        self.assertRegex(started["task_id"], r"^[1-9][0-9]*$")
        self.assertRegex(started["run_id"], r"^[1-9][0-9]*$")
        run = operation_store.get_run(int(started["run_id"]))
        self.assertEqual("codex_retry", run["task_type"])
        self.assertEqual(account_id, run["account_id"])
        self.assertEqual(str(run["batch_id"]), payload["batch_id"])


    def test_codex_stop_bulk_cancels_only_codex_runs(self):
        first_id = 2**53 + 1
        second_id = first_id + 1
        for account_id, email in ((first_id, "codex@example.com"), (second_id, "plan@example.com")):
            record_fixtures.create_account({"id": account_id, "email": email})
        codex = operation_store.create_runtime_task(
            task_type="codex_retry", account_id=first_id, email="codex@example.com",
        )
        plan = operation_store.create_runtime_task(
            task_type="plan_check", account_id=second_id, email="plan@example.com",
        )

        client = create_app(auth_code="test-auth").test_client()
        response = client.post("/api/codex/stop-bulk", json={"account_ids": [str(first_id), str(second_id)]},
                               headers={"X-Auth-Code": "test-auth"})

        self.assertEqual(200, response.status_code)
        result = response.get_json()
        self.assertEqual(1, result["stopped_count"])
        self.assertEqual(1, result["skipped_count"])
        self.assertEqual(str(first_id), result["stopped"][0]["id"])
        self.assertEqual(str(codex["run"]["id"]), result["stopped"][0]["run_id"])
        self.assertEqual(str(second_id), result["skipped"][0]["id"])
        self.assertEqual("run_not_active", result["skipped"][0]["reason_code"])
        self.assertEqual("cancelled", operation_store.get_run(codex["run"]["id"])["status"])
        self.assertEqual("queued", operation_store.get_run(plan["run"]["id"])["status"])


    def test_codex_execution_bulk_errors_are_json(self):
        client = create_app(auth_code="test-auth").test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        for path, submitter, body in (
            ("retry-bulk", "submit_reauthorization", {"account_ids": [1]}),
            ("stop-bulk", "cancel_reauthorization", {"account_ids": [1]}),
            ("refresh-token-bulk", "submit_refresh", {"filenames": ["codex-a.json"]}),
        ):
            with (
                self.subTest(path=path),
                patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
                patch.object(codex_bulk_submission, submitter, side_effect=ValueError("idempotency_key_conflict")),
            ):
                invalid = client.post(f"/api/codex/{path}", json=["not an object"])
                self.assertEqual(400, invalid.status_code)
                self.assertFalse(invalid.get_json()["ok"])
                conflict = client.post(f"/api/codex/{path}", json=body)
                self.assertEqual(409, conflict.status_code)
                self.assertEqual("idempotency_key_conflict", conflict.get_json()["reason_code"])
