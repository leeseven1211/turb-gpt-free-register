"""使用真实隔离 PostgreSQL 验证在线结果与当前凭据的绑定。"""
import json
from unittest.mock import patch

from core.accounts.plans import service as plans

from core.storage import accounts
from core.storage.accounts import credentials
from core.storage.accounts.credential_results import bind_result, capture_reference
from core.storage.accounts.credential_state import token_state
from tests.storage_support import record_fixtures
from tests.support_pg import PostgresTestCase


class CredentialOnlineWritebackTests(PostgresTestCase):
    def setUp(self):
        self.account_id = record_fixtures.create_account({
            "email": "online-writeback@example.test", "access_token": "old-token",
        })
        credentials.save_session(self.account_id, "old-token")

    def reference(self):
        return credentials.current_reference(self.account_id)

    def account(self):
        return record_fixtures.snapshot_account(self.account_id)

    def test_successful_plan_query_confirms_current_token_without_serializing_reference(self):
        result = bind_result({"ok": True, "http_status": 200, "current_plan_type": "free"}, self.reference())
        self.assertTrue(accounts.update_account_plan_check(acc_id=self.account_id, result=result))
        account = self.account()
        self.assertEqual("has", token_state(account))
        self.assertNotIn("old-token", account["plan_check_result_json"])
        self.assertEqual({"ok": True, "http_status": 200, "current_plan_type": "free"},
                         json.loads(account["plan_check_result_json"]))

    def test_old_plan_success_does_not_revalidate_or_overwrite_replacement_token(self):
        reference = self.reference()
        credentials.save_session(self.account_id, "replacement-token")
        result = bind_result({"ok": True, "http_status": 200, "current_plan_type": "plus"}, reference)
        self.assertFalse(accounts.update_account_plan_check(acc_id=self.account_id, result=result))
        account = self.account()
        self.assertEqual("replacement-token", account["access_token"])
        self.assertEqual("unverified", token_state(account))
        self.assertNotEqual("plus", account.get("current_plan_type"))

    def test_network_or_security_failure_preserves_prior_token_verdict(self):
        credentials.record_verification(self.reference(), outcome="verified", http_status=200, source="fixture")
        for result in ({"ok": False, "http_status": 503, "error": "network_failure"},
                       {"ok": False, "http_status": 403, "error": "security_challenge"}):
            with self.subTest(result=result):
                self.assertTrue(accounts.update_account_liveness(self.account_id, bind_result(result, self.reference())))
                self.assertEqual("has", token_state(self.account()))
                self.assertEqual("failed", self.account()["live_check_status"])

    def test_at_401_is_rejected_but_refresh_password_401_does_not_reject_old_at(self):
        result = {"ok": False, "http_status": 401, "error": "password_change_required"}
        self.assertTrue(accounts.update_account_liveness(
            self.account_id, bind_result(result, self.reference(), refresh=True),
        ))
        self.assertEqual("unverified", token_state(self.account()))
        self.assertTrue(accounts.update_account_liveness(self.account_id, bind_result(result, self.reference())))
        self.assertEqual("invalid_401", token_state(self.account()))

    def test_refresh_saves_and_validates_new_token_in_one_transaction(self):
        result = bind_result({"ok": True, "status": "live", "http_status": 200,
                              "access_token": "fresh-token", "session": {"accessToken": "fresh-token"}},
                             self.reference(), refresh=True)
        self.assertTrue(accounts.update_account_liveness(self.account_id, result))
        account = self.account()
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual("has", token_state(account))
        self.assertEqual(account["token_revision"], account["token_verification_revision"])

    def test_delayed_refresh_cannot_replace_token_after_another_credential_change(self):
        reference = self.reference()
        credentials.save_session(self.account_id, "replacement-token")
        result = bind_result({"ok": True, "status": "live", "access_token": "late-token"}, reference, refresh=True)
        self.assertFalse(accounts.update_account_liveness(self.account_id, result))
        self.assertEqual("replacement-token", self.account()["access_token"])
        self.assertEqual("unverified", token_state(self.account()))

    def test_registration_recheck_401_keeps_plan_snapshot_but_rejects_current_token(self):
        with (
            patch.object(plans, "_wait_for_rate_slot"),
            patch.object(plans, "_registration_recheck_delay", return_value=1),
            patch.object(plans.time, "sleep"),
            patch.object(plans, "check_account_plan", side_effect=[
                {"ok": True, "http_status": 200, "current_plan_type": "free"},
                {"ok": False, "http_status": 401, "error": "token_revoked"},
            ]),
        ):
            result = plans._query_account_plan(
                account_id=self.account_id, email="online-writeback@example.test",
                access_token="old-token", trigger="registration_auto", proxy=None, timezone_offset_min="-",
            )
        self.assertTrue(result["ok"])
        self.assertTrue(accounts.update_account_plan_check(acc_id=self.account_id, result=result))
        self.assertEqual("free", self.account()["current_plan_type"])
        self.assertEqual("invalid_401", token_state(self.account()))

    def test_repeating_confirmed_refresh_writeback_is_idempotent(self):
        result = bind_result({"ok": True, "status": "live", "access_token": "fresh-token"},
                             self.reference(), refresh=True)
        self.assertTrue(accounts.update_account_liveness(self.account_id, result))
        revision = self.account()["token_revision"]
        self.assertTrue(accounts.update_account_liveness(self.account_id, result))
        self.assertEqual(revision, self.account()["token_revision"])
        self.assertEqual("has", token_state(self.account()))

    def test_snapshot_replaced_before_reference_capture_is_still_fenced(self):
        snapshot = self.account()
        credentials.save_session(self.account_id, "replacement-token")
        reference = capture_reference(snapshot, account_id=self.account_id, expected_token="old-token")
        self.assertIsNotNone(reference)
        self.assertEqual(snapshot["token_revision"], reference.revision)
        result = bind_result({"ok": True, "access_token": "late-token"}, reference, refresh=True)
        self.assertFalse(accounts.update_account_liveness(self.account_id, result))
        self.assertEqual("replacement-token", self.account()["access_token"])

    def test_recheck_network_observation_preserves_success_and_blocks_older_rejection(self):
        from core.storage.accounts.credential_results import record_result

        initial = self.reference()
        delayed = self.reference()
        recheck = self.reference()
        result = bind_result({"ok": True, "http_status": 200}, recheck, observations=[
            (initial, {"ok": True, "http_status": 200}),
            (recheck, {"ok": False, "http_status": 503}),
        ])
        self.assertTrue(record_result(result, source="plan_check"))
        self.assertEqual("has", token_state(self.account()))
        self.assertEqual(recheck.observation_id, self.account()["token_last_observation_id"])
        self.assertFalse(credentials.record_verification(delayed, outcome="rejected", http_status=401))

    def test_request_exception_keeps_observation_to_block_older_response(self):
        from core.storage.accounts.credential_results import bind_exception, record_result, request_result

        delayed = self.reference()
        latest = self.reference()
        error = TimeoutError("fixture_timeout")
        with self.assertRaises(TimeoutError) as caught:
            request_result(lambda: (_ for _ in ()).throw(error), latest)
        self.assertIs(error, caught.exception)
        result = bind_exception({"ok": False, "error": "fixture_timeout"}, error)
        self.assertTrue(record_result(result, source="plan_check"))
        self.assertFalse(credentials.record_verification(delayed, outcome="rejected", http_status=401))
        self.assertEqual("unverified", token_state(self.account()))
