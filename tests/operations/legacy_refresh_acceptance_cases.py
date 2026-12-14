"""LegacyCodexRefreshCollectionTests 的Acceptance回归场景。"""
from unittest.mock import patch
from core.codex import token_refresh_service as refresh
from core.operations import task_gateway
from core.storage.operations import store
from tests.storage_support import record_fixtures
from tests.storage_support import operations_legacy_refresh as fixture
from tests.storage_support import operations_legacy_retry_probe as probe


from tests.operations.support_legacy_refresh import _submit

class AcceptanceLegacyCodexRefreshCollectionCases:
    def test_one_and_twenty_manual_retries_have_constant_sql(self):
        counts = []
        for ids in ([1], list(range(2, 22))):
            accounts = self.accounts()
            with probe.count_statements() as statements:
                result = _submit(self.tasks(ids), accounts)
            self.assertEqual({status for _, status in result.values()}, {202})
            counts.append(len(statements))
            for task_id, (payload, _) in result.items():
                run = store.get_run(payload["run_id"])
                self.assertEqual(run["task_type"], "codex_token_refresh")
                self.assertTrue(run["data"]["manual_retry_unknown"])
                self.assertEqual(run["data"]["config_snapshot"]["request_timeout"], 17)
                self.assertEqual(run["data"]["credential_filename"],
                                 f"codex-legacy-refresh-{task_id - 1000}-free.json")
                self.assertNotIn("isolated-refresh", str(run))
                account = record_fixtures.snapshot_account(task_id - 1000)
                self.assertEqual(account["codex_active_run_id"], run["id"])
                self.assertEqual(account["codex_status"], "success")
                self.assertEqual(account["codex_execution_status"], "queued")
        self.assertEqual(counts[0], counts[1], counts)
        self.assertLessEqual(counts[1], 14, counts)


    def test_manual_unknown_retry_ignores_marker_and_old_durable_unknown_fence(self):
        fixture.update_credential('codex-legacy-refresh-1-free.json', {'oauth_refresh_error': 'request_unknown: needs_reconciliation'})
        previous = store.create_runtime_task(task_type="codex_token_refresh", account_id=1,
            email="legacy-refresh-1@example.test")
        fixture.make_previous_unknown(previous)
        first = _submit(self.tasks([1]), self.accounts())[1001]
        self.assertEqual(first[1], 202, first)
        self.assertTrue(first[0]["accepted"])
        run = store.get_run(first[0]["run_id"])
        self.assertTrue(run["data"]["manual_retry_unknown"])
        first_key = fixture.finish_retry_failed(first[0]["task_id"], run["id"])
        second = _submit(self.tasks([1]), self.accounts())[1001]
        second_key = fixture.task_source_id(second[0]["task_id"])
        self.assertNotEqual(first_key, second_key)
        self.assertIn(":task-center-retry:", first_key)


    def test_summary_filename_has_priority_and_invalid_missing_refresh_and_reauth_match_single(self):
        tasks = self.tasks(range(1, 7))
        tasks[1001]["data"]["credential_filename"] = "codex-nonexistent-free.json"
        tasks[1002]["result_summary"]["filename"] = "../bad"
        tasks[1003]["result_summary"]["filename"] = "codex-nonexistent-free.json"
        fixture.update_credential('codex-legacy-refresh-4-free.json', {'content': {'email': 'legacy-refresh-4@example.test', 'access_token': 'isolated-access'}})
        fixture.update_credential('codex-legacy-refresh-5-free.json', {'oauth_refresh_error': 'invalid_grant'})
        fixture.update_credential('codex-legacy-refresh-6-free.json', {'sub2api_http_status': 401})
        result = _submit(tasks, self.accounts())
        self.assertEqual([result[index][1] for index in tasks], [202, 400, 400, 400, 400, 400])
        self.assertEqual(result[1001][0]["filename"], "codex-legacy-refresh-1-free.json")
        self.assertEqual(result[1002][0]["error"], "Codex 凭证不存在")
        self.assertEqual(result[1003][0]["error"], "Codex 凭证不存在")
        self.assertEqual([result[index][0]["error_code"] for index in (1004, 1005, 1006)],
                         ["reauth_required"] * 3)


    def test_credential_email_decides_real_account_and_deactivation_marks_all_its_credentials(self):
        tasks = self.tasks([1])
        tasks[1001]["result_summary"]["filename"] = "codex-legacy-refresh-2-free.json"
        # 历史 Task 的账号仍有效；凭据属于另一账号时原入口按凭证邮箱重新关联。
        record_fixtures.update_account(2, {"account_status": "deactivated",
            "account_status_reason": "isolated-deactivation"})
        record_fixtures.create_codex_credential({"filename": "codex-duplicate-2-free.json",
            "email": "legacy-refresh-2@example.test", "content": {"access_token": "isolated",
                "refresh_token": "isolated-refresh"}})
        result = _submit(tasks, self.accounts())[1001]
        self.assertEqual(result[1], 400, result)
        self.assertEqual(result[0]["error_code"], "account_deactivated", result)
        credentials = fixture.credentials_for_email("legacy-refresh-2@example.test")
        self.assertEqual(len(credentials), 2)
        for credential in credentials:
            self.assertEqual(credential["oauth_account_status"], "deactivated")
            self.assertEqual(credential["oauth_status"], "deactivated")
            self.assertEqual(credential["oauth_account_status_reason"], "isolated-deactivation")


    def test_duplicate_targets_and_existing_active_runs_return_original_busy_reference(self):
        tasks = self.tasks([1, 2, 3])
        tasks[1002]["result_summary"]["filename"] = "codex-legacy-refresh-1-free.json"
        active = store.create_runtime_task(task_type="plan_check", account_id=3,
            email="legacy-refresh-3@example.test")
        replies = _submit(tasks, self.accounts())
        self.assertEqual([replies[index][1] for index in tasks], [202, 409, 409])
        self.assertEqual(replies[1002][0]["run_id"], replies[1001][0]["run_id"])
        self.assertEqual(replies[1003][0]["run_id"], active["run"]["id"])
        self.assertEqual(replies[1003][0]["task_id"], active["id"])


    def test_missing_real_account_uses_reference_error_and_provider_id_is_not_local_id(self):
        tasks = self.tasks([1])
        fixture.update_credential('codex-legacy-refresh-1-free.json', {'email': 'unregistered@example.test', 'account_id': '1', 'content': {'email': 'unregistered@example.test', 'access_token': 'isolated', 'refresh_token': 'isolated-refresh'}})
        reply = _submit(tasks, self.accounts())[1001]
        self.assertEqual(reply[1], 400)
        self.assertEqual(reply[0]["error_code"], "account_reference_missing")


    def test_batch_insert_failure_rolls_back_all_tasks_runs_and_account_projection(self):
        accounts = self.accounts()
        with probe.fail_event_write():
            result = _submit(self.tasks([1, 2]), accounts)
        self.assertEqual({status for _, status in result.values()}, {400})
        self.assertEqual({payload["error_code"] for payload, _ in result.values()}, {"durable_submit_failed"})
        self.assertEqual(fixture.task_and_run_counts(), (0, 0))
        self.assertIsNone(record_fixtures.snapshot_account(1).get("codex_active_run_id"))


    def test_web_acceptance_does_not_install_handler_or_start_dispatcher(self):
        with patch.object(refresh, "_register_worker", side_effect=AssertionError("Worker assembly owns handlers")), \
                patch.object(task_gateway, "start_dispatcher", side_effect=AssertionError("Web must only notify")):
            reply = _submit(self.tasks([1]), self.accounts())[1001]
        self.assertEqual(reply[1], 202, reply)
