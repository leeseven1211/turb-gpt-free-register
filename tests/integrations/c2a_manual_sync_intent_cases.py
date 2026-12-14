from tests.storage_support import other_records
"""C2AManualSyncTests：intent 场景，沿用原测试类收集与夹具。"""
from unittest.mock import patch
from core.integrations.c2a import client, manual_sync
from core.operations import concurrency, task_gateway
from core.storage.operations import store as operation
from tests.storage_support import integration_private_facts
from tests.integrations.test_c2a_manual_sync import fixture_token


class C2AManualSyncIntentCases:
    def test_target_keeps_a_newer_valid_c2a_at(self):
        for issued_at in (self.local_issued_at + 30, None):
            with self.subTest(issued_at=issued_at):
                queued = self.queue_target(f"remote-at-newer-{issued_at}")
                remote_state = self.target_state(
                    access_token_issued_at=issued_at, access_token_expires_at=self.local_expires_at + 30,
                )
                with patch.object(client, "get_account_sync_state", return_value=remote_state), \
                        patch.object(client, "update_account_access_token") as update, \
                        patch.object(client, "verify_safe_mutation_policy") as safety:
                    self.assertTrue(self.execute(queued)["ok"])

                update.assert_not_called()
                safety.assert_not_called()
                run = integration_private_facts.operations_store_get_run(queued["run_id"])
                self.assertEqual("c2a_remote_at_newer", run["result_summary"]["reason_code"])
                self.assertEqual("c2a-account-17", run["result_summary"]["c2a_account_id"])
                self.assertFalse(run["result_summary"]["updated"])
                self.assertNotIn("remote_intent", run["data"])


    def test_newer_issued_at_does_not_hide_confirmed_remote_invalidation(self):
        queued = self.queue_target()
        remote_state = self.target_state(
            access_token_issued_at=self.local_issued_at + 30, access_token_expires_at=self.local_expires_at + 30,
            access_token_status="invalid", status_reason_code="auth_invalid",
        )
        with patch.object(client, "get_account_sync_state", side_effect=[remote_state, self.target_state(token_matches=True)]), \
                patch.object(client, "update_account_access_token", return_value={
                    "id": "c2a-account-17", "updated": True, "backend_identity": "fixture-c2a-backend",
                }) as update:
            self.assertTrue(self.execute(queued)["ok"])

        update.assert_called_once()


    def test_target_respects_fractional_local_issued_at_even_with_later_local_expiry(self):
        other_records.update_account(self.account_id, changes={'access_token': fixture_token({'iat': self.local_issued_at + 0.25, 'exp': self.local_expires_at, 'https://api.openai.com/profile': {'email': 'manual-c2a@example.test'}})})
        queued = self.queue_target()
        remote_state = self.target_state(
            access_token_issued_at=self.local_issued_at + 30,
            access_token_expires_at=self.local_expires_at - 30,
        )
        with patch.object(client, "get_account_sync_state", return_value=remote_state), \
                patch.object(client, "update_account_access_token") as update:
            self.assertTrue(self.execute(queued)["ok"])

        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("c2a_remote_at_newer", run["result_summary"].get("reason_code"))
        update.assert_not_called()


    def test_target_records_token_conflict_as_rejected(self):
        queued = self.queue_target()
        conflict = client.C2AError("update_account", "c2a_remote_token_conflict", "C2A 其他账号已使用该 AT")
        with patch.object(client, "get_account_sync_state", return_value=self.target_state()), \
                patch.object(client, "update_account_access_token", side_effect=conflict):
            self.assertFalse(self.execute(queued)["ok"])

        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("c2a_remote_token_conflict", run["result_summary"]["error_code"])
        self.assertEqual("rejected", run["data"]["remote_receipt"]["receipt_state"])


    def test_queue_saves_only_account_reference_and_backend_summary(self):
        queued = self.queue()

        self.assertTrue(queued["accepted"])
        self.assertEqual("queued", queued["status"])
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual(manual_sync.TASK_TYPE, run["task_type"])
        self.assertEqual("c2a_sync", concurrency.resolve_admission_class(run).key)
        self.assertEqual({"backend_identity": "fixture-c2a-backend"}, run["data"])
        self.assertNotIn(self.local_token, str(run["data"]))


    def test_unique_remote_account_updates_current_at_and_confirms_receipt(self):
        queued = self.queue()
        with patch.object(client, "find_unique_account", return_value=self.remote_account()) as find, patch.object(
            client, "update_account_access_token",
            return_value={"id": "c2a-account-17", "updated": True, "backend_identity": "fixture-c2a-backend"},
        ) as update:
            result = self.execute(queued)

        self.assertTrue(result["ok"])
        self.assertEqual("success", result["status"])
        find.assert_called_once_with(
            "manual-c2a@example.test",
            expected_backend="fixture-c2a-backend",
            checkpoint=find.call_args.kwargs["checkpoint"],
        )
        update.assert_called_once()
        self.assertEqual("c2a-account-17", update.call_args.args[0])
        self.assertEqual(self.local_token, update.call_args.args[1])
        self.assertEqual("fixture-c2a-backend", update.call_args.kwargs["expected_backend"])
        self.assertTrue(callable(update.call_args.kwargs["checkpoint"]))
        self.assertEqual(
            client.SafeMutationPolicy("fixture-c2a-backend"),
            update.call_args.kwargs["safe_mutation_policy"],
        )
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("success", run["status"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])
        self.assertTrue(run["data"]["remote_receipt"]["detail"]["remote_result_confirmed"])
        self.assertNotIn(self.local_token, str(run))


    def test_missing_remote_account_creates_with_current_at_and_confirms_receipt(self):
        queued = self.queue()
        missing = client.C2AError("find_account", "c2a_account_missing", "未找到同邮箱账号")
        with patch.object(client, "find_unique_account", side_effect=missing), patch.object(
            client, "create_account_access_token",
            return_value={"id": "c2a-account-new", "created": True, "backend_identity": "fixture-c2a-backend"},
        ) as create, patch.object(client, "update_account_access_token") as update:
            result = self.execute(queued)

        self.assertTrue(result["ok"])
        self.assertEqual("success", result["status"])
        create.assert_called_once_with(
            "manual-c2a@example.test", self.local_token,
            refresh_token="fixture-platform-refresh-token",
            expected_backend="fixture-c2a-backend",
            checkpoint=create.call_args.kwargs["checkpoint"],
            safe_mutation_policy=client.SafeMutationPolicy("fixture-c2a-backend"),
        )
        update.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertTrue(run["result_summary"]["created"])
        self.assertFalse(run["result_summary"]["updated"])
        self.assertEqual("c2a-account-new", run["result_summary"]["c2a_account_id"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])
        self.assertNotIn(self.local_token, str(run))


    def test_ambiguous_remote_email_never_creates_or_updates(self):
        queued = self.queue()
        ambiguous = client.C2AError("find_account", "c2a_account_ambiguous", "同邮箱存在多条账号")
        with patch.object(client, "find_unique_account", side_effect=ambiguous), patch.object(
            client, "create_account_access_token",
        ) as create, patch.object(client, "update_account_access_token") as update:
            self.assertFalse(self.execute(queued)["ok"])

        create.assert_not_called()
        update.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("c2a_account_ambiguous", run["result_summary"]["error_code"])
        self.assertNotIn("remote_intent", run["data"])


    def test_create_timeout_can_be_retried_as_update_when_remote_account_now_exists(self):
        queued = self.queue()
        missing = client.C2AError("find_account", "c2a_account_missing", "未找到同邮箱账号")
        timeout = client.C2AError("create_account", "c2a_timeout", "C2A 请求超时")
        with patch.object(client, "find_unique_account", side_effect=missing), patch.object(
            client, "create_account_access_token", side_effect=timeout,
        ) as create, patch.object(manual_sync.time, "sleep") as sleep:
            self.assertFalse(self.execute(queued)["ok"])

        create.assert_called_once()
        sleep.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("unknown", run["data"]["remote_receipt"]["receipt_state"])
        task = operation.get_task(queued["task_id"])
        retried = task_gateway.default_operation_retry(task)
        self.assertTrue(retried["accepted"])
        with patch.object(client, "find_unique_account", return_value=self.remote_account()), patch.object(
            client, "create_account_access_token",
        ) as create, patch.object(
            client, "update_account_access_token", return_value={"id": "c2a-account-17", "updated": True},
        ) as update:
            result = self.execute(retried)

        self.assertTrue(result["ok"])
        create.assert_not_called()
        update.assert_called_once()
        self.assertEqual("unknown", integration_private_facts.operations_store_get_run(queued["run_id"])["data"]["remote_receipt"]["receipt_state"])


    def test_lookup_failure_never_creates_an_account(self):
        queued = self.queue()
        failure = client.C2AError("find_account", "c2a_response_invalid", "账号列表格式无效")
        with patch.object(client, "find_unique_account", side_effect=failure), patch.object(
            client, "create_account_access_token",
        ) as create, patch.object(client, "update_account_access_token") as update:
            self.assertFalse(self.execute(queued)["ok"])

        create.assert_not_called()
        update.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("c2a_response_invalid", run["result_summary"]["error_code"])
        self.assertNotIn("remote_intent", run["data"])
