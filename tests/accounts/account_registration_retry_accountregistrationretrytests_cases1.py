import importlib
import uuid
from unittest.mock import Mock, patch
from core import db
from core.registration import service as registration_service
from webui.app import create_app
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_registration_retry_accountregistrationretrytests_cases1_scenario

"""账号入口只适配原注册任务，不另建注册流程。"""



class AccountRegistrationRetryTestsCases1:
    def test_single_route_continues_original_registration_and_whitelists_result(self):
        account = self._account()
        job, _ = self._chain(account)
        with patch.object(registration_service, "retry_jobs", return_value={job: {
            "ok": True, "created": True, "job": {"id": 81, "access_token": "private-token"},
            "source_job_id": job, "retry_action": "registration_resume", "message": "已创建",
            "operation_task_id": 91, "run_id": 92, "private_context": "private",
        }}) as execute:
            response = self._post(account)
        self.assertEqual(202, response.status_code)
        result = response.get_json()
        self.assertEqual(1, result["started_count"])
        self.assertEqual({"account_id": account, "job_id": 81, "source_job_id": job,
                          "retry_action": "registration_resume", "message": "已创建",
                          "operation_task_id": 91, "run_id": 92}, result["started"][0])
        execute.assert_called_once_with([job], workers=1)
        self.assertNotIn("private", str(result))

    def test_list_finds_original_attempt_when_job_account_id_is_empty(self):
        account = self._account()
        root, _ = self._chain(account, job_account=False)
        self.assertEqual({"available": True, "source_job_id": root, "action": "registration_resume",
                          "label": "继续邮箱验证", "reason": "注册尚未完成；复用原邮箱和已保存密码继续同一账号验证",
                          "active": False}, self._projection(account))

    def test_no_source_and_imported_accounts_have_no_registration_action(self):
        account = self._account()
        projection = self._projection(account)
        self.assertIsInstance(projection, dict)
        self.assertFalse(projection["available"])
        self.assertIn("原注册", projection["reason"])
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertEqual(account, result["skipped"][0]["account_id"])
        execute.assert_not_called()

    def test_email_alone_can_show_active_registration_but_cannot_select_failed_source(self):
        account = self._account()
        job = account_record_fixtures.create_registration_job({
            "job_uuid": str(uuid.uuid4()), "job_type": "registration", "email": "pending@example.test",
            "status": "failed",
        })

        projection = self._projection(account)
        self.assertFalse(projection["available"])
        self.assertFalse(projection["active"])
        self.assertIsNone(projection["source_job_id"])
        with patch.object(registration_service, "retry_jobs") as retry:
            self.assertEqual(200, self._post(account).status_code)
        retry.assert_not_called()

        account_record_fixtures.update_registration_job(job, {"status": "running"})
        projection = self._projection(account)
        self.assertTrue(projection["active"])
        self.assertEqual(job, projection["source_job_id"])
        with patch.object(registration_service, "retry_jobs") as retry:
            response = self._post(account)
        self.assertEqual(202, response.status_code)
        self.assertEqual(job, response.get_json()["reused"][0]["source_job_id"])
        retry.assert_not_called()

    def test_latest_child_is_selected_instead_of_old_failure(self):
        account = self._account()
        root, attempt = self._chain(account)
        child = self._child(root, attempt, account)
        self.assertEqual(child, self._projection(account)["source_job_id"])

    def test_later_success_prevents_old_failed_registration_from_resuming(self):
        account = self._account(access_token="valid-token", codex_status="success", totp_secret="test-secret",
                                plan_check_status="success", extra_json={
                                    "account_password": "confirmed-password", "account_password_state": "confirmed"})
        root, attempt = self._chain(account)
        self._child(root, attempt, account, status="success")
        self.assertFalse(self._projection(account)["available"])
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertEqual(1, result["skipped_count"])
        execute.assert_not_called()

    def test_active_chain_is_reused_without_dispatching_another_run(self):
        account = self._account()
        root, attempt = self._chain(account)
        child = self._child(root, attempt, account, status="running")
        projection = self._projection(account)
        self.assertTrue(projection["active"])
        self.assertFalse(projection["available"])
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertEqual(child, result["reused"][0]["job_id"])
        self.assertEqual(0, result["started_count"])
        self.assertEqual(1, result["reused_count"])
        execute.assert_not_called()

    def test_two_distinct_attempts_never_choose_an_arbitrary_old_failure(self):
        account = self._account()
        self._chain(account)
        self._chain(account)
        projection = self._projection(account)
        self.assertFalse(projection["available"])
        self.assertIn("多个", projection["reason"])

    def test_wrong_email_binding_is_not_a_registration_source(self):
        account = self._account()
        self._chain(account, email="someone-else@example.test")
        projection = self._projection(account)
        self.assertFalse(projection["available"])

    def test_bulk_deduplicates_accounts_and_keeps_skips(self):
        account = self._account()
        job, _ = self._chain(account)
        missing = self._account("no-job@example.test")
        with patch.object(registration_service, "retry_jobs", return_value={job: {
            "ok": True, "created": True, "job": {"id": 81}, "retry_action": "registration_resume", "message": "已创建",
        }}) as execute:
            response = self.client.post("/api/accounts/registration-retry-bulk", json={
                "account_ids": [account, account, missing, 999999],
            }, headers=self.headers)
        result = response.get_json()
        self.assertEqual(202, response.status_code)
        self.assertEqual(1, result["started_count"])
        self.assertEqual(2, result["skipped_count"])
        execute.assert_called_once_with([job], workers=1)

    def test_bulk_submits_eligible_sources_once_and_keeps_individual_outcomes(self):
        first = self._account("first@example.test")
        first_job, _ = self._chain(first, email="first@example.test")
        second = self._account("second@example.test")
        second_job, _ = self._chain(second, email="second@example.test")
        unavailable = self._account("unavailable@example.test")
        with patch.object(registration_service, "retry_jobs", return_value={
            first_job: {"ok": True, "created": True, "job": {"id": 81}, "message": "已创建"},
            second_job: {"ok": True, "reused": True, "job": {"id": 82}, "message": "已在执行"},
        }) as execute, patch.object(registration_service, "retry_job") as single:
            response = self.client.post("/api/accounts/registration-retry-bulk", json={
                "account_ids": [first, unavailable, second, first],
            }, headers=self.headers)
        result = response.get_json()
        self.assertEqual(202, response.status_code)
        execute.assert_called_once_with([first_job, second_job], workers=1)
        single.assert_not_called()
        self.assertEqual([first], [item["account_id"] for item in result["started"]])
        self.assertEqual([second], [item["account_id"] for item in result["reused"]])
        self.assertEqual([unavailable], [item["account_id"] for item in result["skipped"]])

    def test_malformed_bulk_and_single_bodies_are_rejected(self):
        with patch.object(registration_service, "retry_jobs") as execute:
            for payload in ([], {}, {"account_ids": []}, {"account_ids": "1"}, {"account_ids": [True]},
                            {"account_ids": [0]}, {"account_ids": [1.5]}, {"account_ids": [2**63]},
                            {"account_ids": list(range(1, 502))}):
                with self.subTest(payload=payload):
                    response = self.client.post("/api/accounts/registration-retry-bulk", json=payload, headers=self.headers)
                    self.assertEqual(400, response.status_code)
            self.assertEqual(400, self.client.post("/api/accounts/1/registration-retry", json=[], headers=self.headers).status_code)
        execute.assert_not_called()

    def test_both_commands_require_existing_authentication(self):
        for url in ("/api/accounts/1/registration-retry", "/api/accounts/registration-retry-bulk"):
            self.assertEqual(401, self.client.post(url, json={"account_ids": [1]}).status_code)

    def test_click_reloads_latest_source_after_list_was_rendered(self):
        account = self._account()
        root, attempt = self._chain(account)
        self.assertTrue(self._projection(account)["available"])
        child = self._child(root, attempt, account, status="pending")
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertEqual(child, result["reused"][0]["job_id"])
        execute.assert_not_called()

    def test_projection_failure_does_not_break_account_listing(self):
        account = self._account()
        module = importlib.import_module("core.accounts.registration_retry")
        with patch.object(module, "project_accounts", side_effect=RuntimeError("private db detail")):
            projection = self._projection(account)
        self.assertFalse(projection["available"])
        self.assertNotIn("private", str(projection))

    def test_account_completion_stays_an_independent_action(self):
        account = self._account()
        self._chain(account)
        with patch("webui.runtime.WebUIContext.enqueue_account_completion", return_value={
            "accepted": True, "task_id": 81,
        }) as complete, patch.object(registration_service, "retry_jobs") as execute:
            client = create_app(auth_code="retry-test").test_client()
            result = client.post(f"/api/accounts/{account}/action", json={"action": "complete"}, headers=self.headers)
        self.assertEqual(202, result.status_code)
        self.assertEqual(81, result.get_json()["task_id"])
        complete.assert_called_once()
        execute.assert_not_called()

    def test_real_retry_creates_child_on_original_attempt_without_running_worker(self):
        account = self._account()
        root, attempt = self._chain(account)
        account_record_fixtures.update_registration_job(root, {"data": {"config_snapshot": {"registration_driver": "protocol"}}})
        with patch.object(registration_service, "get_executor", return_value=Mock()), patch.object(
            registration_service, "start_dispatcher"
        ) as start_dispatcher, patch.object(registration_service, "notify_dispatch") as notify_dispatch:
            response = self._post(account)
        self.assertEqual(202, response.status_code)
        created = response.get_json()["started"][0]
        child = db.get_job(created["job_id"])
        self.assertNotEqual(root, child["id"])
        self.assertEqual(root, child["root_job_id"])
        self.assertEqual(account, child["account_id"])
        self.assertEqual(attempt, child["attempt_id"])
        self.assertEqual("registration_resume", child["job_type"])
        self.assertIs(child["registration_dispatch_ready"], True)
        start_dispatcher.assert_called_once_with()
        notify_dispatch.assert_called_once_with()

    def test_active_attempt_with_no_job_account_or_email_is_still_reused(self):
        account = self._account()
        root, _ = self._chain(account, job_account=False, status="running")
        account_record_fixtures.update_registration_job(root, {"email": ""})
        self.assertTrue(self._projection(account)["active"])
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertEqual(root, result["reused"][0]["job_id"])
        execute.assert_not_called()

    def test_read_failure_returns_actionable_skip_instead_of_server_error(self):
        account = self._account()
        module = importlib.import_module("core.accounts.registration_retry")
        with patch.object(module, "project_accounts", side_effect=RuntimeError("private db detail")):
            response = self._post(account)
        self.assertEqual(200, response.status_code)
        result = response.get_json()
        self.assertEqual(1, result["skipped_count"])
        self.assertNotIn("private", str(result))

    def test_compact_projection_never_forwards_extra_registration_fields(self):
        from webui.route_helpers import _compact_account_for_list
        result = _compact_account_for_list({"id": 1, "registration_retry": {
            "available": True, "source_job_id": 2, "action": "registration_resume",
            "label": "继续注册", "reason": "", "active": False, "private_context": "must-stay-private",
        }})
        self.assertEqual(6, len(result["registration_retry"]))
        self.assertNotIn("must-stay-private", str(result))

    def test_job_account_link_can_resolve_attempt_without_attempt_account_link(self):
        account = self._account()
        root, attempt = self._chain(account)
        account_registration_retry_accountregistrationretrytests_cases1_scenario.job_account_link_can_resolve_attempt_without_attempt_account_link_database_3(attempt)
        projection = self._projection(account)
        self.assertTrue(projection["available"])
        self.assertEqual(root, projection["source_job_id"])
