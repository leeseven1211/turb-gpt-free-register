"""C2AManualSyncTests：uploads 场景，沿用原测试类收集与夹具。"""
import time
from types import SimpleNamespace
from unittest.mock import patch
from core.integrations.c2a import client, platform_oauth, upload_credentials
from core.operations import concurrency
from core.storage.operations import store as operation
from tests.storage_support import codex_compatibility
from tests.storage_support import integration_private_facts
from tests.integrations.test_c2a_manual_sync import fixture_token


class C2AManualSyncUploadsCases:
    def test_upload_uses_the_prepared_pair_instead_of_the_web_access_token(self):
        pair_at = "fixture-platform-access-token"
        self.prepare.return_value = SimpleNamespace(
            access_token=pair_at, refresh_token="fixture-paired-rt", id_token="", expires_at=int(time.time()) + 3600,
        )
        queued = self.queue()
        with patch.object(client, "find_unique_account", return_value=self.remote_account()), patch.object(
            client, "update_account_access_token", return_value={"id": "c2a-account-17", "updated": True},
        ) as update:
            result = self.execute(queued)
        self.assertTrue(result["ok"])
        self.assertEqual(("c2a-account-17", pair_at), update.call_args.args)
        self.assertEqual("fixture-paired-rt", update.call_args.kwargs.get("refresh_token"))
        self.assertEqual(pair_at, self.readback.call_args.args[2])
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertNotIn(pair_at, repr(run))
        self.assertNotIn("fixture-paired-rt", repr(run))


    def test_upload_cannot_succeed_when_remote_credentials_are_not_refreshable(self):
        self.readback.return_value = {"token_matches": True, "can_refresh_access_token": False}
        queued = self.queue()
        with patch.object(client, "find_unique_account", return_value=self.remote_account()), patch.object(
            client, "update_account_access_token", return_value={"id": "c2a-account-17", "updated": True},
        ):
            result = self.execute(queued)
        self.assertFalse(result["ok"])
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("attention_required", run["status"])
        self.assertEqual("c2a_credentials_unconfirmed", run["result_summary"]["error_code"])
        self.assertFalse(run["result_summary"]["remote_update_confirmed"])
        self.assertEqual("unknown", run["data"]["remote_receipt"]["receipt_state"])
        self.assertEqual("c2a_credentials_unconfirmed", run["diagnostic"]["primary"]["reason_code"])
        self.assertEqual("c2a_credentials_readback", run["diagnostic"]["primary"]["location"]["operation"])
        readback = next(item for item in run["diagnostic"]["actions"] if item["operation"] == "c2a_credentials_readback")
        self.assertEqual("unconfirmed", readback["business_result"])
        self.assertEqual("received", readback["response"])


    def test_platform_failure_preserves_web_refresh_receipt_without_a_c2a_write(self):
        web_token = fixture_token({
            "iat": int(time.time()), "exp": int(time.time()) + 3600,
            "https://api.openai.com/profile": {"email": "manual-c2a@example.test"},
        })
        def authenticate(**kwargs):
            context = kwargs["operation_context"]
            request_id = f"token-refresh:{context.run_id}:fixture"
            context.remote_request_started("token_refresh", request_id=request_id)
            result = {"ok": True, "status": "live", "access_token": web_token}
            returned = kwargs["on_authenticated"](result, object())
            self.assertIs(result, returned)
            self.assertTrue(codex_compatibility.update_account_liveness(self.account_id, returned))
            context.remote_request_receipt(
                outcome="confirmed", request_id=request_id, action="token_refresh",
                detail={"remote_result_confirmed": True, "local_business_writeback_confirmed": True, "local_readback_confirmed": True},
            )
            return {"accepted": True, "result": returned}

        self.prepare.side_effect = upload_credentials.prepare_upload_credentials
        queued = self.queue()
        with patch.object(client, "find_unique_account", return_value=self.remote_account()), patch.object(
            upload_credentials, "run_account_live_check_inline", side_effect=authenticate,
        ), patch.object(platform_oauth, "obtain_platform_credentials", side_effect=platform_oauth.PlatformOAuthError(
            "c2a_platform_login_required", "Platform 会话需要重新认证",
        )), patch.object(client, "update_account_access_token") as update:
            self.assertFalse(self.execute(queued)["ok"])
        update.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("c2a_platform_login_required", run["result_summary"]["error_code"])
        self.assertFalse(run["result_summary"]["remote_update_started"])
        self.assertNotIn("remote_intent", run["data"])
        events = operation.get_task(queued["task_id"])["events"]
        self.assertTrue(any(
            event["event_type"] == "c2a.authentication.request_started"
            and event["detail"].get("authentication_submission") is True
            for event in events
        ))
        self.assertTrue(any(
            event["event_type"] == "c2a.authentication.receipt_received"
            and event["detail"].get("authentication_outcome") == "confirmed"
            for event in events
        ))
        self.assertEqual(web_token, codex_compatibility.get_account(self.account_id)["access_token"])
        self.assertTrue(codex_compatibility.get_account(self.account_id)["live_check_ok"])


    def test_matching_target_does_not_authenticate_or_upload_again(self):
        queued = self.queue_target()
        self.readback.return_value = self.target_state(token_matches=True)
        with patch.object(client, "update_account_access_token") as update:
            self.assertTrue(self.execute(queued)["ok"])
        self.prepare.assert_not_called()
        update.assert_not_called()


    def test_target_prepares_credentials_only_after_confirming_a_write_is_needed(self):
        sequence = []
        self.readback.side_effect = lambda *args, **kwargs: (
            sequence.append("read") or self.target_state(token_matches=len(sequence) > 1)
        )
        self.prepare.side_effect = lambda context: sequence.append("authenticate") or self.credentials
        queued = self.queue_target()
        with patch.object(client, "update_account_access_token", side_effect=lambda *args, **kwargs: (
            sequence.append("write") or {"id": "c2a-account-17", "updated": True}
        )):
            self.assertTrue(self.execute(queued)["ok"])
        self.assertEqual(["read", "authenticate", "write", "read"], sequence)


    def test_target_task_pins_original_id_and_reuses_the_same_submission_key(self):
        queued = self.queue_target()
        replay = self.queue_target()

        self.assertTrue(queued["accepted"])
        self.assertEqual(queued["run_id"], replay["run_id"])
        self.assertTrue(replay["reused"])
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual({
            "backend_identity": "fixture-c2a-backend",
            "remote_account_id": "c2a-account-17",
            "monitor_managed": True,
        }, run["data"])
        self.assertEqual("c2a_sync", concurrency.resolve_admission_class(run).key)
        self.assertNotIn(self.local_token, repr(run))


    def test_target_can_only_update_the_original_id(self):
        queued = self.queue_target()
        with patch.object(client, "get_account_sync_state", create=True, side_effect=[
            self.target_state(), self.target_state(token_matches=True),
        ]) as state, \
                patch.object(client, "find_unique_account") as find, \
                patch.object(client, "create_account_access_token") as create, \
                patch.object(client, "update_account_access_token", return_value={
                    "id": "c2a-account-17", "updated": True, "backend_identity": "fixture-c2a-backend",
                }) as update:
            self.assertTrue(self.execute(queued)["ok"])

        self.assertEqual(("c2a-account-17", "manual-c2a@example.test", self.local_token), state.call_args.args)
        self.assertEqual(("c2a-account-17", self.local_token), update.call_args.args)
        self.assertEqual("fixture-c2a-backend", update.call_args.kwargs["expected_backend"])
        find.assert_not_called()
        create.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("c2a-account-17", run["result_summary"]["c2a_account_id"])
        self.assertEqual("confirmed", run["data"]["remote_receipt"]["receipt_state"])


    def test_missing_original_id_never_falls_back_to_search_or_creation(self):
        queued = self.queue_target()
        missing = client.C2AError("get_account", "c2a_remote_account_missing", "C2A 目标账号已不存在")
        with patch.object(client, "get_account_sync_state", create=True, side_effect=missing), \
                patch.object(client, "find_unique_account") as find, \
                patch.object(client, "create_account_access_token") as create, \
                patch.object(client, "update_account_access_token") as update:
            self.assertFalse(self.execute(queued)["ok"])

        find.assert_not_called()
        create.assert_not_called()
        update.assert_not_called()
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertEqual("c2a_remote_account_missing", run["result_summary"]["error_code"])
        self.assertNotIn("remote_intent", run["data"])


    def test_target_retry_reads_back_matching_at_after_a_missing_update_receipt(self):
        original = self.queue_target()
        timeout = client.C2AError("update_account", "c2a_timeout", "C2A 请求超时")
        with patch.object(client, "get_account_sync_state", create=True, side_effect=[
            self.target_state(), self.target_state(token_matches=True),
        ]) as state, patch.object(client, "update_account_access_token", side_effect=timeout) as update:
            self.assertFalse(self.execute(original)["ok"])
            retried = self.queue_target("another-c2a-target-key")
            self.assertTrue(retried["accepted"])
            self.assertNotEqual(original["run_id"], retried["run_id"])
            self.assertTrue(self.execute(retried)["ok"])

        self.assertEqual(2, state.call_count)
        update.assert_called_once()
        failed = integration_private_facts.operations_store_get_run(original["run_id"])
        self.assertEqual("unknown", failed["data"]["remote_receipt"]["receipt_state"])
        verified = integration_private_facts.operations_store_get_run(retried["run_id"])
        self.assertTrue(verified["result_summary"]["remote_already_synced"])
        self.assertNotIn("remote_intent", verified["data"])


    def test_matching_but_invalid_at_requires_refresh_without_posting_again(self):
        cases = (
            {"access_token_status": "invalid"},
            {"access_token_expires_at": int(time.time()) - 1},
            {"backend_status": "异常", "status_reason_code": "auth_invalid"},
        )
        for index, changes in enumerate(cases):
            with self.subTest(changes=changes):
                queued = self.queue_target(f"invalid-at-{index}")
                with patch.object(
                    client, "get_account_sync_state", create=True,
                    return_value=self.target_state(token_matches=True, **changes),
                ), patch.object(client, "update_account_access_token") as update:
                    self.assertFalse(self.execute(queued)["ok"])
                update.assert_not_called()
                run = integration_private_facts.operations_store_get_run(queued["run_id"])
                self.assertEqual("c2a_remote_at_invalid", run["result_summary"]["error_code"])
                self.assertNotIn("remote_intent", run["data"])
