"""真实隔离 PostgreSQL 下的协议改密与失败重跑闭环。"""
import base64
import json
from contextlib import ExitStack
from unittest.mock import patch

from core.accounts.password_setup import reset, reset_completion
from core.storage import postgres as pg, records
from core.storage.accounts import password_recovery, protocol_sessions
from core.storage.accounts.query_fields import _ACCOUNT_TOKEN_STATE
from tests.accounts import test_password_change_completion_store as store_fixtures
from tests.accounts.test_password_change_completion_store import (
    matching_session,
    protocol_session,
)
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response
from tests.support_pg import PostgresTestCase


def _object(value):
    return value if isinstance(value, dict) else json.loads(value)


class PasswordResetP1IntegrationTests(PostgresTestCase):
    # 复用账号、Run、租约夹具，不继承或重复执行存储层的独立用例。
    setUp = store_fixtures.PasswordChangeCompletionStoreTests.setUp
    make_owner = store_fixtures.PasswordChangeCompletionStoreTests.make_owner
    end_owner = store_fixtures.PasswordChangeCompletionStoreTests.end_owner

    def seed_failed_liveness(self):
        previous = {
            "live_check_status": "failed",
            "live_check_ok": False,
            "live_check_http_status": 401,
            "live_check_error": "credential_expired",
            "live_checked_at": "2026-01-01T00:00:00+00:00",
        }
        records.patch_row(records.ACCOUNTS, self.account_id, {
            **previous, "token_expired": True, "token_expires_at": "2000-01-01T00:00:00Z",
        })
        return previous

    def token_filter_state(self):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT {_ACCOUNT_TOKEN_STATE} FROM {pg.qualified('registered_accounts')} a WHERE id=%s",
                (self.account_id,),
            )
            return cur.fetchone()[0]

    def run_reset(self, *, business_ok=True, token="fresh-token"):
        response_session = _ResetSession([_Response(200, {"page": {"type": "new_password"}}), _Response(200)])
        auth = {
            "ok": True, "password_auth_status": "verified", "auth_method": "password_mfa",
            "access_token": token, "session": matching_session(self.email, token),
            "_protocol_session": protocol_session(),
        }
        observed_tokens = []

        def business(token, **_kwargs):
            observed_tokens.append(token)
            stored = records.get_row(records.ACCOUNTS, self.account_id)
            self.assertEqual(token, stored["access_token"])
            self.assertEqual(token, _object(stored["chatgpt_session"])["accessToken"])
            return {
                "ok": True, "account_id": "fixture-account",
                "response_account_id": "fixture-account",
            } if business_ok else {
                "ok": False, "error": "token_revoked", "http_status": 401,
            }

        with ExitStack() as stack:
            stack.enter_context(patch.object(reset, "_session_stale", return_value=False))
            stack.enter_context(patch.object(reset, "_check_reset_mailbox"))
            send = stack.enter_context(patch.object(reset, "_send_reset_otp"))
            stack.enter_context(patch.object(reset, "_wait_reset_otp", return_value="123456"))
            stack.enter_context(patch.object(reset, "request_sentinel_token", return_value="fixture-sentinel"))
            stack.enter_context(patch.object(reset, "build_sentinel_header", return_value=("fixture", "")))
            stack.enter_context(patch.object(reset, "_network_preflight_with_retry", return_value=(
                response_session, "https://auth.openai.com/authorize",
            )))
            stack.enter_context(patch.object(reset, "_run_password_verification", return_value=auth))
            stack.enter_context(patch.object(reset_completion, "check_account_plan", side_effect=business))
            result = reset.run_protocol_password_reset(
                self.email, refresh_before_reset=False,
                execution_fence={
                    "run_id": self.owner["operation_run_id"],
                    "execution_id": self.owner["operation_execution_id"],
                    "lease_token": self.owner["operation_lease_token"],
                },
            )
        return result, send.call_count, observed_tokens

    def test_single_operation_saves_password_token_session_and_private_cookies(self):
        result, reset_count, observed = self.run_reset()
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["credentials_saved"])
        self.assertTrue(result["business_verified"])
        self.assertEqual(1, reset_count)
        self.assertEqual(["fresh-token"], observed)
        account = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertNotEqual("old-password", _object(account["extra_json"])["account_password"])
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual(protocol_session(), protocol_sessions.load_session(self.account_id, self.email))
        self.assertFalse(password_recovery.resume_manual_password_change(**self.owner).completion_pending)

    def test_successful_reset_replaces_failed_token_state_after_business_verification(self):
        previous = self.seed_failed_liveness()
        payload = base64.urlsafe_b64encode(json.dumps({"exp": 4070908800}).encode()).decode().rstrip("=")
        token = f"e30.{payload}.fixture"
        records.patch_row(records.ACCOUNTS, self.account_id, {
            "plan_check_error": "fixture_plan_failure", "codex_error": "fixture_codex_failure",
        })

        result, _, _ = self.run_reset(token=token)

        self.assertTrue(result["ok"], result)
        account = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual("live", account["live_check_status"])
        self.assertTrue(account["live_check_ok"])
        self.assertEqual(200, account["live_check_http_status"])
        self.assertIsNone(account["live_check_error"])
        self.assertFalse(account["token_expired"])
        self.assertEqual("2099-01-01T00:00:00Z", account["token_expires_at"])
        self.assertEqual("fixture_plan_failure", account["plan_check_error"])
        self.assertEqual("fixture_codex_failure", account["codex_error"])
        self.assertNotEqual(previous["live_checked_at"], account["live_checked_at"])
        self.assertEqual("has", self.token_filter_state())

    def test_failed_business_verification_preserves_previous_token_failure(self):
        previous = self.seed_failed_liveness()

        result, _, _ = self.run_reset(business_ok=False)

        self.assertFalse(result["ok"])
        self.assertTrue(result["password_confirmed"])
        self.assertTrue(result["completion_pending"])
        account = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(previous, {key: account.get(key) for key in previous})
        self.assertEqual("invalid_401", self.token_filter_state())

    def test_live_state_write_failure_keeps_password_completion_pending(self):
        self.assert_live_state_write_rolls_back(raises=True)

    def test_live_state_no_update_keeps_password_completion_pending(self):
        self.assert_live_state_write_rolls_back(raises=False)

    def assert_live_state_write_rolls_back(self, *, raises):
        previous = self.seed_failed_liveness()
        original = records.patch_row

        def fail_live_state(table, account_id, changes, **kwargs):
            if changes.get("live_check_status") == "live":
                if raises:
                    raise RuntimeError("fixture_live_state_write_failed")
                return False
            return original(table, account_id, changes, **kwargs)

        with patch.object(records, "patch_row", side_effect=fail_live_state):
            result, _, _ = self.run_reset()

        self.assertFalse(result["ok"])
        self.assertEqual("credential_completion", result["stage"])
        self.assertTrue(password_recovery.resume_manual_password_change(**self.owner).completion_pending)
        account = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(previous, {key: account.get(key) for key in previous})

    def test_business_failure_then_new_run_only_completes_existing_password(self):
        result, reset_count, _ = self.run_reset(business_ok=False)
        self.assertFalse(result["ok"])
        self.assertTrue(result["password_confirmed"])
        self.assertTrue(result["completion_pending"])
        self.assertEqual("token_revoked", result["cause_code"])
        self.assertEqual(1, reset_count)
        before = records.get_row(records.ACCOUNTS, self.account_id)
        stored_password = _object(before["extra_json"])["account_password"]
        self.end_owner()
        self.owner = self.make_owner()
        result, reset_count, observed = self.run_reset()
        self.assertTrue(result["ok"], result)
        self.assertEqual(0, reset_count)
        self.assertEqual(["fresh-token"], observed)
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(stored_password, _object(after["extra_json"])["account_password"])
        self.assertFalse(password_recovery.resume_manual_password_change(**self.owner).completion_pending)
