import importlib
import uuid
from unittest.mock import patch
from core.codex import operation_service as codex_operation_service
from core.registration import service as registration_service
from tests.storage_support import account_statement_capture
from core.storage.operations import store as operation_store
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access

"""账号入口只适配原注册任务，不另建注册流程。"""



class AccountRegistrationRetryTestsCases2:
    def test_missing_root_never_uses_child_as_an_unrelated_registration(self):
        account = self._account()
        root, attempt = self._chain(account)
        self._child(root, attempt, account)
        account_record_access.delete_registration_jobs([root])
        self.assertFalse(self._projection(account)["available"])

    def test_deactivated_account_cannot_resume_a_matching_registration(self):
        account = self._account(account_status="deactivated")
        self._chain(account)
        self.assertFalse(self._projection(account)["available"])
        with patch.object(registration_service, "retry_jobs") as execute:
            result = self._post(account).get_json()
        self.assertIn("废号", result["skipped"][0]["reason"])
        execute.assert_not_called()

    def test_retry_sources_use_three_set_queries_or_stop_after_missing_accounts(self):

        from core.storage.registration.account_retry_sources import read_account_retry_sources

        linked_account = self._account()
        root, _ = self._chain(linked_account)
        extra_accounts = [self._account(f"extra-{i}@example.test") for i in range(7)]
        execute = account_statement_capture.original_execute()

        def read(ids):
            with (
                account_statement_capture.task_query_scope(),
                patch.object(account_statement_capture.cursor_target(), "execute", autospec=True, side_effect=execute) as statements,
                patch.object(account_statement_capture.postgres_target(), "connect", wraps=account_statement_capture.original_connect()) as connections,
            ):
                result = read_account_retry_sources(
                    ids,
                    active_statuses=("pending", "running"),
                    registration_types=("registration", "registration_resume"),
                    postprocess_types=("twofa_retry", "codex_retry"),
                )
            self.assertEqual(1, connections.call_count)
            return result, statements.call_count

        (_, _, one_jobs), one_count = read([linked_account])
        (_, _, many_jobs), many_count = read([linked_account, *extra_accounts])
        self.assertIn(root, one_jobs)
        self.assertIn(root, many_jobs)
        self.assertEqual((3, 3), (one_count, many_count))
        self.assertEqual((({}, {}, {}), 1), read([2**63 - 1]))

    def test_projection_connection_count_does_not_grow_per_account(self):
        module = importlib.import_module("core.accounts.registration_retry")
        accounts = []
        for index in range(8):
            email = f"bounded-{index}@example.test"
            account = self._account(email)
            self._chain(account, email=email)
            accounts.append({"id": account})
        module.project_accounts(accounts)
        with patch.object(account_statement_capture.postgres_target(), "connect", wraps=account_statement_capture.original_connect()) as connections:
            small = module.project_accounts(accounts[:1])
            small_count = connections.call_count
        with patch.object(account_statement_capture.postgres_target(), "connect", wraps=account_statement_capture.original_connect()) as connections:
            large = module.project_accounts(accounts)
            large_count = connections.call_count
        self.assertTrue(small[accounts[0]["id"]]["available"])
        self.assertTrue(all(item["available"] for item in large.values()))
        self.assertGreater(small_count, 0)
        self.assertEqual(small_count, large_count)

    def test_active_twofa_child_is_reused_as_part_of_original_registration_chain(self):
        account = self._account(access_token="valid-token", codex_status="success", plan_check_status="success")
        root, attempt = self._chain(account)
        child = self._child(root, attempt, account, status="running")
        account_record_fixtures.update_registration_job(child, {"job_type": "twofa_retry"})
        projection = self._projection(account)
        self.assertTrue(projection["active"])
        self.assertFalse(projection["available"])
        self.assertEqual(child, projection["source_job_id"])
        with patch.object(registration_service, "retry_jobs") as execute:
            response = self._post(account)
        result = response.get_json()
        self.assertEqual(1, result["reused_count"])
        self.assertEqual(child, result["reused"][0]["job_id"])
        execute.assert_not_called()

    def test_postprocessing_history_does_not_replace_original_registration_source(self):
        account = self._account(access_token="valid-token", codex_status="success", plan_check_status="success")
        root, attempt = self._chain(account)
        child = self._child(root, attempt, account)
        account_record_fixtures.update_registration_job(child, {"job_type": "twofa_retry"})
        projection = self._projection(account)
        self.assertFalse(projection["active"])
        self.assertEqual(root, projection["source_job_id"])
        self.assertEqual("twofa", projection["action"])

    def test_unrelated_active_account_action_is_not_a_registration_chain(self):
        account = self._account()
        root, _ = self._chain(account)
        account_record_fixtures.create_registration_job({
            "job_uuid": str(uuid.uuid4()), "job_type": "twofa_retry", "account_id": account,
            "status": "running", "email": "pending@example.test",
        })
        projection = self._projection(account)
        self.assertFalse(projection["active"])
        self.assertEqual(root, projection["source_job_id"])

    def test_real_codex_busy_result_keeps_existing_task_and_run_in_reused(self):
        account = self._account(access_token="valid-token", codex_status="failed", plan_check_status="success",
                                totp_secret="test-secret")
        self._chain(account)
        active = operation_store.create_runtime_task(
            task_type="fixture_auth", account_id=account, email="pending@example.test",
            resource_family="openai_interactive",
        )
        with (
            patch.object(codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(codex_operation_service, "_deployment_unavailable", return_value=None),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
        ):
            response = self._post(account)
        result = response.get_json()
        self.assertEqual(202, response.status_code)
        self.assertEqual(0, result["started_count"])
        self.assertEqual(0, result["skipped_count"])
        self.assertEqual(1, result["reused_count"])
        item = result["reused"][0]
        self.assertEqual(active["id"], item["task_id"])
        self.assertEqual(active["run"]["id"], item["run_id"])
        self.assertEqual("codex", item["retry_action"])
        self.assertIn("已有", item["message"])
