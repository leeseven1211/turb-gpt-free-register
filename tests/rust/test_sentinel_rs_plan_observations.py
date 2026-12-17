"""Rust 注册套餐首查、复查及凭据写回的隔离库回归。"""
from unittest.mock import patch

from core.accounts.plans import registration_execution, service as plans
from core.storage.accounts import credentials
from core.storage.accounts.credential_state import token_state
from tests.storage_support import record_fixtures
from tests.support_pg import PostgresTestCase


def _first_success():
    return {
        "ok": True,
        "http_status": 200,
        "attempt_count": 1,
        "accounts_json": {"accounts": {"default": {"account": {"plan_type": "free"}}}},
    }


class NativePlanObservationTests(PostgresTestCase):
    email = "rust-plan@example.test"
    token = "rust-plan-fixture"

    def setUp(self):
        self.account_id = record_fixtures.create_account({"email": self.email})
        credentials.save_session(self.account_id, self.token)

    def reference(self):
        return registration_execution.capture_native_plan_reference(self.account_id, self.token)

    def account(self):
        return record_fixtures.snapshot_account(self.account_id)

    def save(self, initial, references, recheck=None):
        with (
            patch.object(plans.account_task_store, "create_task", return_value=777),
            patch.object(plans, "TaskReporter"),
            patch.object(plans, "check_account_plan", side_effect=AssertionError("重复发起 HTTP")),
            patch.object(registration_execution, "capture_native_plan_reference") as capture,
        ):
            result = registration_execution.persist_native_registration_plan_check(
                account_id=self.account_id, email=self.email, proxy="", access_token=self.token,
                native_plan={
                    "enabled": True, "initial": initial, "recheck": recheck,
                    "_request_references": references,
                },
            )
        capture.assert_not_called()
        return result

    def test_401_recheck_rejects_token_and_keeps_first_success(self):
        refs = (self.reference(), self.reference())
        result = self.save(_first_success(), refs, {"ok": False, "http_status": 401, "attempt_count": 1})
        self.assertTrue(result["ok"])
        account = self.account()
        self.assertEqual("free", account["current_plan_type"])
        self.assertEqual("invalid_401", token_state(account))
        self.assertEqual(refs[1].observation_id, account["token_last_observation_id"])
        self.assertNotIn(self.token, account["plan_check_result_json"])
        self.assertNotIn("_request_references", account["plan_check_result_json"])

    def test_failed_recheck_keeps_authenticated_result_and_records_newer_observation(self):
        refs = (self.reference(), self.reference())
        self.save(_first_success(), refs, {"ok": False, "http_status": 502, "attempt_count": 1})
        account = self.account()
        self.assertEqual("free", account["current_plan_type"])
        self.assertEqual("has", token_state(account))
        self.assertEqual(refs[1].observation_id, account["token_last_observation_id"])

    def test_wait_failure_before_recheck_is_not_an_http_observation(self):
        refs = (self.reference(), self.reference())
        result = self.save(_first_success(), refs, {"ok": False, "http_status": None, "attempt_count": 0})
        self.assertTrue(result["ok"])
        self.assertEqual(2, len(result["promotion_query_history"]))
        self.assertEqual(refs[0].observation_id, self.account()["token_last_observation_id"])

    def test_wait_failure_before_initial_does_not_affect_credentials(self):
        before = self.account().get("token_last_observation_id")
        result = self.save({"ok": False, "attempt_count": 0, "http_status": None}, (self.reference(),))
        self.assertFalse(result["ok"])
        self.assertEqual(0, result["attempt_count"])
        self.assertEqual(before, self.account().get("token_last_observation_id"))

    def test_old_response_cannot_validate_replaced_token_even_if_value_reused(self):
        initial = self.reference()
        credentials.save_session(self.account_id, "replacement")
        credentials.save_session(self.account_id, self.token)
        self.save(_first_success(), (initial,))
        self.assertEqual("unverified", token_state(self.account()))
        self.assertNotEqual("free", self.account().get("current_plan_type"))

    def test_child_json_cannot_supply_credential_references(self):
        result = self.save(_first_success(), [{"account_id": self.account_id}])
        self.assertTrue(result["ok"])
        self.assertEqual("unverified", token_state(self.account()))
