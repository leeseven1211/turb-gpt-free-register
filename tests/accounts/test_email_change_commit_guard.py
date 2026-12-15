"""换绑受控存储接口的真实执行权、回执归属与跨代保护。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
from threading import Barrier
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import accounts
from core.storage.accounts import credentials, device_profiles, protocol_sessions
from core.storage.operations import store as operation
from tests.storage_support import record_fixtures as records
from tests.storage_support.device_profiles import encrypted_device_payload
from tests.storage_support.orm_rows import mapped_operations
from tests.support_pg import PostgresTestCase


class EmailChangeGuardCase(PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        operation.reset_ready()
        operation.init()
        self.first, self.second = "a@example.test", "b@example.test"
        self.account_id = records.create_account({"email": self.first, "email_source": "outlook"})
        self.assertTrue(device_profiles.save_profile(self.account_id, self.first, {"device_id": "existing"}))
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.first, {"sample": "first"}))

    def owner(self, email, task_type="email_change"):
        task = operation.create_runtime_task(
            task_type=task_type, account_id=self.account_id, email=email, source_system="native_operations",
        )
        run_id = task["run"]["id"]
        operation.claim_run(run_id, execution_id="example-owner", worker_pid=123)
        lease = operation.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        fence = dict(run_id=run_id, execution_id="example-owner", lease_token=lease)
        return dict(execution_fence=fence, verify_request_id=f"example-verify-{run_id}")

    def prepare(self, owner, email):
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook", **owner))
        self.assertTrue(accounts.mark_account_email_change_running(
            self.account_id, email, source="outlook", **owner,
        ))

    def receipt(self, owner, *, confirmed=True, outcome="response_received"):
        params = dict(**owner["execution_fence"], action="change_email.verify", request_id=owner["verify_request_id"])
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        operation.record_remote_receipt(**params, outcome=outcome, detail={
            "response_observed": True, "remote_result_confirmed": confirmed,
        })

    def commit(self, destination, owner, *, ok=True, source="outlook"):
        return accounts.finish_account_email_change(
            self.account_id, ok=ok, new_email=destination, source=source, **owner,
        )

    def snapshot(self):
        row = records.snapshot_account(self.account_id)
        return (row, encrypted_device_payload(self.account_id),
                protocol_sessions.load_session(self.account_id, row["email"]))


class EmailChangeCommitGuardTests(EmailChangeGuardCase):
    def test_concurrent_duplicate_then_newer_credentials_are_preserved(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner)
        barrier = Barrier(2)

        def send():
            barrier.wait(timeout=15)
            return self.commit(self.second, owner)

        with ThreadPoolExecutor(2) as workers:
            calls = [workers.submit(send) for _ in range(2)]
            self.assertEqual([call.result(timeout=30) for call in calls], [True, True])
        self.assertEqual(records.snapshot_account(self.account_id)["email_binding_version"], 1)
        credentials.save_session(self.account_id, "synthetic-subsequent")
        records.update_account(self.account_id, {"live_check_ok": True, "live_check_status": "success"})
        protocol_sessions.save_session(self.account_id, self.second, {"sample": "latest"})
        before = self.snapshot()
        with mapped_operations() as mapped:
            self.assertTrue(self.commit(self.second, owner))
            self.assertFalse(self.commit(self.second, owner, ok=False))
            self.assertFalse(self.commit(self.second, owner, source="icloud_hide"))
            self.assertFalse(self.commit(self.first, {}))
        self.assertEqual(mapped["write"], [])
        self.assertEqual(before, self.snapshot())

    def test_missing_or_unconfirmed_evidence_is_not_authority(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, {}))
        self.assertFalse(self.commit(self.second, owner))
        self.receipt(owner, confirmed=False)
        self.assertFalse(self.commit(self.second, owner))
        self.assertFalse(self.commit(self.second, owner, ok=False))
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook"))
        self.assertFalse(accounts.mark_account_email_change_running(self.account_id, self.second))
        self.assertEqual(before, self.snapshot())

    def test_wrong_execution_request_target_and_source_do_not_write(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner)
        before = self.snapshot()
        for key in ("execution_id", "lease_token"):
            bad = {**owner["execution_fence"], key: "expired"}
            with self.assertRaises(PermissionError):
                self.commit(self.second, {**owner, "execution_fence": bad})
        self.assertFalse(self.commit(self.second, {**owner, "verify_request_id": "other"}))
        self.assertFalse(self.commit("other@example.test", owner))
        self.assertFalse(self.commit(self.second, owner, source="different"))
        self.assertEqual(before, self.snapshot())

    def test_rollback_does_not_mark_commit_or_change_binding(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner)
        before = self.snapshot()
        with patch.object(credentials, "save_session", return_value=False):
            with self.assertRaisesRegex(RuntimeError, "凭据写回失败"):
                self.commit(self.second, owner)
        self.assertEqual(before, self.snapshot())
        data = operation.get_run(owner["execution_fence"]["run_id"])["data"]
        self.assertNotIn("committed_version", data["email_change_binding"])
        self.assertTrue(self.commit(self.second, owner))

    def test_same_addresses_after_a_new_generation_reject_old_receipts(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner)
        self.assertTrue(self.commit(self.second, owner))
        # 旧执行仍活动时模拟外部已核验的下一代绑定，旧回执不能再被判为成功。
        records.update_account(self.account_id, {"email_binding_version": 3})
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, owner))
        self.assertFalse(self.commit(self.second, owner, ok=False))
        self.assertEqual(before, self.snapshot())

    def test_other_task_or_no_prior_preparation_never_grants_permission(self):
        owner = self.owner(self.first, task_type="plan_check")
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook"))
        with self.assertRaises(PermissionError):
            accounts.mark_account_email_change_running(self.account_id, self.second, source="outlook", **owner)
        with self.assertRaises(PermissionError):
            self.commit(self.second, owner)

    def test_two_real_changes_only_own_their_generation(self):
        first = self.owner(self.first)
        self.prepare(first, self.second)
        self.receipt(first)
        self.assertTrue(self.commit(self.second, first))
        fence = first["execution_fence"]
        operation.record_remote_receipt(
            **fence, action="change_email.verify", request_id=first["verify_request_id"],
            outcome="confirmed", detail={
                "remote_result_confirmed": True, "local_business_writeback_confirmed": True,
                "local_readback_confirmed": True,
            },
        )
        operation.finish_run(**fence, status="success")
        operation.release_account_lease(fence["run_id"], fence["lease_token"])
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook"))
        # 重跑会复制上一代的自定义标记，但新 Run 不能冒认上一笔成功。
        prior = operation.get_run(fence["run_id"])
        retried = operation.retry_runtime_task(prior["task_id"], expected_previous_run_id=fence["run_id"])
        run_id = retried["id"]
        operation.claim_run(run_id, execution_id="second-owner", worker_pid=124)
        token = operation.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        second = {
            "execution_fence": dict(run_id=run_id, execution_id="second-owner", lease_token=token),
            "verify_request_id": f"example-verify-{run_id}",
        }
        self.assertEqual(operation.get_run(run_id)["data"]["email_change_binding"]["run_id"], fence["run_id"])
        self.assertFalse(self.commit(self.second, second))
        self.prepare(second, self.first)
        self.receipt(second)
        self.assertTrue(self.commit(self.first, second))
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.first, {"sample": "fresh"}))
        before = self.snapshot()
        self.assertEqual(before[0]["email_binding_version"], 2)
        self.assertEqual(before[0]["email"], self.first)
        for ok in (True, False):
            with self.assertRaises(PermissionError):
                self.commit(self.second, first, ok=ok)
            self.assertFalse(self.commit(self.second, {}, ok=ok))
        self.assertEqual(before, self.snapshot())

    def test_rejection_only_clears_own_pending_claim(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner, confirmed=False, outcome="rejected")
        self.assertFalse(self.commit(self.second, owner))
        self.assertFalse(self.commit(self.second, {**owner, "verify_request_id": "stale"}, ok=False))
        self.assertTrue(self.commit(self.second, owner, ok=False))
        current = records.snapshot_account(self.account_id)
        self.assertEqual(current["email"], self.first)
        self.assertFalse(current.get("email_change_pending_op"))
        self.assertNotIn("email_binding_version", current)
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook"))

    def test_preparation_after_remote_response_is_rejected(self):
        owner = self.owner(self.first)
        self.receipt(owner)
        before = self.snapshot()
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook", **owner))
        self.assertFalse(accounts.mark_account_email_change_running(
            self.account_id, self.second, source="outlook", **owner,
        ))
        self.assertFalse(self.commit(self.second, owner))
        self.assertEqual(before, self.snapshot())

    def test_conflicting_intent_account_does_not_authorize_writeback(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        params = dict(**owner["execution_fence"], action="change_email.verify", request_id=owner["verify_request_id"])
        operation.record_remote_intent(**params, detail={"account_id": self.account_id + 1})
        operation.record_remote_receipt(**params, outcome="response_received", detail={"remote_result_confirmed": True})
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, owner))
        self.assertEqual(before, self.snapshot())

    def test_final_receipt_without_local_marker_cannot_create_a_commit(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        params = dict(**owner["execution_fence"], action="change_email.verify", request_id=owner["verify_request_id"])
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        operation.record_remote_receipt(**params, outcome="confirmed", detail={
            "remote_result_confirmed": True, "local_business_writeback_confirmed": True,
            "local_readback_confirmed": True,
        })
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, owner))
        self.assertEqual(before, self.snapshot())

    def test_conflicting_rejection_must_not_release_pending_operation(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)
        self.receipt(owner, outcome="rejected", confirmed=True)
        before = self.snapshot()
        self.assertFalse(self.commit(self.second, owner, ok=False))
        self.assertEqual(before, self.snapshot())

    def test_preparation_cannot_resume_after_intent_or_confirmation(self):
        owner = self.owner(self.first)
        self.prepare(owner, self.second)

        def prepare_again():
            return accounts.mark_account_email_change_running(
                self.account_id, self.second, source="outlook", **owner,
            )

        before = self.snapshot()
        self.assertTrue(prepare_again())
        params = dict(**owner["execution_fence"], action="change_email.verify", request_id=owner["verify_request_id"])
        operation.record_remote_intent(**params, detail={"account_id": self.account_id})
        self.assertFalse(prepare_again())
        operation.record_remote_receipt(**params, outcome="response_received", detail={"remote_result_confirmed": True})
        self.assertFalse(prepare_again())
        self.assertEqual(before, self.snapshot())
        self.assertTrue(self.commit(self.second, owner))
        self.assertFalse(prepare_again())
        self.assertTrue(self.commit(self.second, owner))
