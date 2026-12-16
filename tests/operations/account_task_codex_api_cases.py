"""Codex API 任务、筛选与停止回归。"""
from pathlib import Path
from unittest.mock import patch
from core.codex import bulk_submission as codex_bulk_submission
from core.codex import operation_service as codex_operation_service
from core.operations import task_gateway
from webui.app import create_app
from tests.webui.host_source_support import rendered_script_assets, rendered_style_assets
from tests.storage_support import ancillary_operations, ancillary_task_facts, record_fixtures
from tests.storage_support import operations_account_facts as fixture


class AccountCodexApiCases:
    def test_operations_list_uses_unified_task_ids(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        # 旧任务表在模块加载时绑定 schema，需与本用例的统一任务表一致。
        with ancillary_task_facts.isolated_legacy_schema(self.schema):
            task = fixture.seed_unified_live_check()
            response = client.get("/api/operations?page_size=20")
        self.assertEqual(200, response.status_code)
        self.assertEqual([task["id"]], [item["id"] for item in response.get_json()["items"]])
        self.assertEqual("live_check", response.get_json()["items"][0]["task_type"])

    def test_ui_contains_unified_task_center_and_at_expiry(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        html = client.get("/", headers={"X-Auth-Code": "test-auth"}).get_data(as_text=True)
        styles = rendered_style_assets(html)
        scripts = rendered_script_assets(html)
        self.assertTrue(styles)
        self.assertTrue(scripts)
        for asset in (*styles, *scripts):
            response = client.get(f"/static/{asset}")
            try:
                self.assertEqual(response.status_code, 200, asset)
                html += "\n" + response.get_data(as_text=True)
            finally:
                response.close()
        self.assertIn('id="app"', html)
        self.assertIn('data-auth-mode="console"', html)
        self.assertNotIn("/static/js/", html)
        self.assertNotIn("/static/task-center/", html)
        self.assertNotIn("/static/css/", html)
        self.assertNotIn('id="accountTaskLogPanel"', html)
        self.assertNotIn('data-codex-log=', html)

        root = Path(__file__).resolve().parents[2]
        sidebar = (root / "frontend/src/app/sidebarMenu.ts").read_text(encoding="utf-8")
        self.assertIn("tab: 'tasks'", sidebar)
        self.assertIn("label: '任务中心'", sidebar)
        self.assertLess(sidebar.index("tab: 'codex'"), sidebar.index("tab: 'tasks'"))
        self.assertLess(sidebar.index("tab: 'tasks'"), sidebar.index("tab: 'outlook'"))

        shell = (root / "frontend/src/app/ConsoleShell.vue").read_text(encoding="utf-8")
        self.assertIn('id="accountTasksPanel"', shell)
        self.assertEqual(1, shell.count('id="task-center-root"'))
        self.assertNotIn('id="accountTaskLogPanel"', shell)

        accounts_presentation = (
            root / "frontend/src/features/accounts/accountStatusPresentation.ts"
        ).read_text(encoding="utf-8")
        accounts_cell = (
            root / "frontend/src/features/accounts/AccountTableCell.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("label: '正常'", accounts_presentation)
        self.assertIn("label: '过期'", accounts_presentation)
        self.assertIn("const code = tokenVerificationHttpStatus(r)", accounts_presentation)
        self.assertIn("label: `失效 · ${code || '未知'}`", accounts_presentation)
        self.assertIn('data-account-copy-secret="access_token"', accounts_cell)

        accounts_panel = (
            root / "frontend/src/app/panels/AccountsPanel.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("getLiveCheckDriver: () => props.store.getConfiguredLiveCheckDriver()", accounts_panel)
        action_source = (
            root / "frontend/src/features/accounts/queuedActions.ts"
        ).read_text(encoding="utf-8")
        self.assertIn("driver: deps.configuredLiveCheckDriver()", action_source)
        self.assertIn("'/api/accounts/check-live-bulk'", action_source)
        self.assertIn("配置驱动", action_source)
        self.assertIn("实际驱动", action_source)
        self.assertIn("result.live_check_driver", action_source)
        shell_css = "\n".join(
            path.read_text(encoding="utf-8")
            for path in sorted((root / "frontend/src/styles/shell").glob("*.css"))
        )
        self.assertIn("white-space: normal", shell_css)
        self.assertIn("flex: 1 1 auto;", shell_css)
        self.assertIn("min-height: 0;", shell_css)
        self.assertIn("overflow: auto;", shell_css)


    def test_codex_retry_creates_account_task_instance(self):
        app = create_app(auth_code="test-auth")
        client = app.test_client()
        client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        with (
            patch("core.runtime.capabilities.require_feature", return_value=(True, "")),
            patch.object(codex_operation_service, "submit", return_value={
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
            patch.object(codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(codex_operation_service, "_deployment_unavailable", return_value=None),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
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
        run = ancillary_operations.operation_run(int(started["run_id"]))
        self.assertEqual("codex_retry", run["task_type"])
        self.assertEqual(account_id, run["account_id"])
        self.assertEqual(str(run["batch_id"]), payload["batch_id"])


    def test_codex_stop_bulk_cancels_only_codex_runs(self):
        first_id = 2**53 + 1
        second_id = first_id + 1
        for account_id, email in ((first_id, "codex@example.com"), (second_id, "plan@example.com")):
            record_fixtures.create_account({"id": account_id, "email": email})
        codex = ancillary_task_facts.create_runtime_task(
            task_type="codex_retry", account_id=first_id, email="codex@example.com",
        )
        plan = ancillary_task_facts.create_runtime_task(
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
        self.assertEqual("cancelled", ancillary_operations.operation_run(codex["run"]["id"])["status"])
        self.assertEqual("queued", ancillary_operations.operation_run(plan["run"]["id"])["status"])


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
