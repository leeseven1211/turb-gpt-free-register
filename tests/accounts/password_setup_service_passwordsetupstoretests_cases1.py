from __future__ import annotations
import json
from unittest.mock import patch
from core.storage.accounts import password_recovery as store
from tests.storage_support import account_record_fixtures
from tests.storage_support import password_setup_service_passwordsetupstoretests_cases1_scenario
from tests.storage_support import password_setup_service_passwordsetupstoretests_cases1_observations1
from tests.accounts.password_setup_samples import matching_session, identity_token
from tests.storage_support import account_record_hooks

"""协议补密码的真实私有检查点、执行围栏及服务编排。"""





class PasswordSetupStoreTestsCases1:
    def test_verified_original_password_and_new_session_are_saved_atomically(self):
        self.existing_password()
        cp = self.prepare()
        confirmed = store.save_password_recovery_session(cp.recovery_id, **self.owner,
            access_token="fresh-token", session_info=matching_session(self.email),
            verified_password="Existing-pass-42", auth_method="password_mfa_totp", password_auth_status="verified")
        self.assertEqual("confirmed", confirmed.state)
        self.assertEqual("Existing-pass-42", confirmed.password)
        self.assertNotEqual(cp.password, confirmed.password)
        self.assertIsNone(store.resume_password_recovery(**self.owner))
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual("fixture-totp-secret", account["totp_secret"])
        self.assertEqual("Existing-pass-42", self.extra()["account_password"])
        self.assertEqual("confirmed", self.extra()["account_password_state"])
        self.assertEqual("verified", account["last_password_auth_status"])
        self.assertEqual(42, self.extra()["preserved"])
        observed_1 = password_setup_service_passwordsetupstoretests_cases1_observations1.verified_original_password_and_new_session_are_saved_atomically_observations_15(cp)
        self.assertEqual('existing_password_login', observed_1)

    def test_unsubmitted_candidate_is_not_mistaken_for_verified_original_password(self):
        self.existing_password()
        cp = self.prepare()
        with self.assertRaisesRegex(store.PasswordRecoveryError, "password_login_confirmation_mismatch"):
            store.save_password_recovery_session(cp.recovery_id, **self.owner,
                access_token="fresh-token", session_info=matching_session(self.email),
                verified_password=cp.password, password_auth_status="verified")
        self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])
        self.assertEqual(cp.password, store.resume_password_recovery(**self.owner).password)

    def test_dispatched_candidate_is_preserved_when_original_password_is_verified(self):
        self.existing_password()
        cp = self.transition(self.prepare(), "started")
        cp = self.transition(cp, "unknown")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "password_login_confirmation_not_prepared"):
            store.save_password_recovery_session(cp.recovery_id, **self.owner,
                access_token="fresh-token", session_info=matching_session(self.email),
                verified_password="Existing-pass-42", password_auth_status="verified")
        pending = store.resume_password_recovery(**self.owner)
        self.assertEqual("unknown", pending.state)
        self.assertEqual(cp.password, pending.password)

    def test_session_failure_rolls_back_original_password_confirmation(self):
        self.existing_password()
        cp = self.prepare()
        original_patch = account_record_hooks.original_patch()
        def fail_session(collection, row_id, values, **kwargs):
            if "access_token" in values:
                raise RuntimeError("fixture session persistence failed")
            return original_patch(collection, row_id, values, **kwargs)
        with patch.object(account_record_hooks.patch_target(), "patch_row", side_effect=fail_session):
            with self.assertRaisesRegex(RuntimeError, "fixture session persistence failed"):
                store.save_password_recovery_session(cp.recovery_id, **self.owner,
                    access_token="fresh-token", session_info=matching_session(self.email),
                    verified_password="Existing-pass-42", password_auth_status="verified")
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("old-token", account["access_token"])
        self.assertNotEqual("verified", account.get("last_password_auth_status"))
        self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)
        self.assertEqual(cp.password, store.resume_password_recovery(**self.owner).password)

    def test_original_password_confirmation_requires_matching_session_and_token(self):
        self.existing_password()
        cp = self.prepare()
        invalid_sessions = (
            {},
            {"accessToken": "fresh-token"},
            {"accessToken": "fresh-token", "user": {}},
            matching_session("other@example.test"),
            matching_session(self.email, "different-token"),
            {"user": {"email": self.email}},
        )
        for info in invalid_sessions:
            with self.subTest(kind=tuple(info)):
                with self.assertRaisesRegex(store.PasswordRecoveryError, "session_context_invalid"):
                    store.save_password_recovery_session(cp.recovery_id, **self.owner,
                        access_token="fresh-token", session_info=info, verified_password="Existing-pass-42",
                        password_auth_status="verified")
                account = account_record_fixtures.snapshot_account(self.account_id)
                self.assertEqual("old-token", account["access_token"])
                self.assertNotEqual("verified", account.get("last_password_auth_status"))
                self.assertNotEqual("confirmed", self.extra().get("account_password_state"))
                self.assertEqual(cp.password, store.resume_password_recovery(**self.owner).password)
                self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)

    def test_token_identity_claim_conflicts_cannot_confirm_original_password(self):
        self.existing_password()
        cp = self.prepare()
        for claims in ({"email": "other@example.test"}, {"user_id": "different-user"},
                       {"account_id": "different-account"}):
            with self.subTest(field=next(iter(claims))):
                token = identity_token(**claims)
                with self.assertRaisesRegex(store.PasswordRecoveryError, "session_context_invalid"):
                    store.save_password_recovery_session(cp.recovery_id, **self.owner,
                        access_token=token, session_info=matching_session(self.email, token),
                        verified_password="Existing-pass-42", password_auth_status="verified")
                self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])
                self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)

    def test_original_password_confirmation_requires_current_password_verification(self):
        self.existing_password()
        cp = self.prepare()
        for status in ("", "skipped", "accepted", "rejected", "unknown"):
            with self.subTest(status=status):
                with self.assertRaisesRegex(store.PasswordRecoveryError, "password_login_confirmation_unverified"):
                    store.save_password_recovery_session(cp.recovery_id, **self.owner,
                        access_token="fresh-token", session_info=matching_session(self.email),
                        verified_password="Existing-pass-42", password_auth_status=status)
                self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)
                self.assertNotEqual("confirmed", self.extra().get("account_password_state"))

    def test_optional_token_identity_claims_do_not_block_a_matching_session(self):
        self.existing_password()
        cp = self.prepare()
        token = identity_token()
        confirmed = store.save_password_recovery_session(cp.recovery_id, **self.owner,
            access_token=token, session_info=matching_session(self.email.upper(), token),
            verified_password="Existing-pass-42", password_auth_status="verified")
        self.assertEqual("confirmed", confirmed.state)
        self.assertEqual("confirmed", self.extra()["account_password_state"])

    def test_setup_candidate_is_private_until_explicit_add_confirmation(self):
        cp = self.prepare()
        self.assertEqual("", cp.old_password)
        self.assertNotIn("account_password", self.extra())
        observed_1 = password_setup_service_passwordsetupstoretests_cases1_observations1.setup_candidate_is_private_until_explicit_add_confirmation_observations_4()
        self.assertNotIn('Candidate-pass-42', observed_1)
        cp = self.transition(cp, "started")
        self.transition(cp, "confirmed", "password_add_response")
        self.assertEqual({"account_password": "Candidate-pass-42", "account_password_state": "confirmed",
                          "preserved": 42}, self.extra())

    def test_combined_setup_requires_password_step(self):
        self.end_owner()
        self.owner = self.make_owner("account_setup_retry", ["password", "twofa"])
        self.assertEqual("prepared", self.prepare().state)

    def test_twofa_and_completion_coordinator_cannot_own_password_candidate(self):
        for task_type, steps in [("twofa_setup", None), ("account_completion", ["password"]),
                                 ("account_setup_retry", ["twofa"])]:
            with self.subTest(task_type=task_type):
                self.end_owner()
                self.owner = self.make_owner(task_type, steps)
                with self.assertRaisesRegex(store.PasswordRecoveryError, "manual_operation_mismatch"):
                    self.prepare()

    def test_add_confirmation_can_replace_an_unverified_local_password(self):
        account_record_fixtures.update_account(self.account_id, {"extra_json": json.dumps({"account_password": "Already-set-1"})})
        cp = self.transition(self.prepare(), "started")
        self.assertEqual("Already-set-1", self.extra()["account_password"])
        self.transition(cp, "confirmed", "password_add_response")
        self.assertEqual("Candidate-pass-42", self.extra()["account_password"])
        self.assertEqual("confirmed", self.extra()["account_password_state"])

    def test_add_response_does_not_confirm_a_password_change_candidate(self):
        cp = store.prepare_password_recovery(**self.owner, candidate_factory=lambda: "Candidate-pass-42")
        cp = self.transition(cp, "started")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "password_add_context_invalid"):
            self.transition(cp, "confirmed", "password_add_response")

    def test_add_does_not_take_over_a_pending_password_change(self):
        store.prepare_password_recovery(**self.owner, candidate_factory=lambda: "Change-pass-42")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            self.prepare()

    def test_password_change_cannot_resume_or_confirm_an_add_candidate(self):
        cp = self.transition(self.prepare(), "started")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(**self.owner, intent="password_change")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            self.transition(cp, "confirmed", "password_change_response")

    def test_legacy_add_candidate_resumes_without_changing_its_password(self):
        cp = store.prepare_password_recovery(**self.owner, candidate_factory=lambda: "Legacy-add-42")
        # 旧版补密码检查点没有 intent；模拟该旧格式，恢复仍复用原私有候选。
        cipher, _ = store._cipher()
        password_setup_service_passwordsetupstoretests_cases1_scenario.legacy_add_candidate_resumes_without_changing_its_password_database_3(cipher, cp)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(**self.owner, intent="password_change")
        resumed = self.prepare()
        self.assertEqual("Legacy-add-42", resumed.password)
        self.assertEqual("password_add", resumed.intent)

    def test_session_write_checks_current_execution_and_preserves_candidate(self):
        cp = self.prepare()
        save_session = getattr(store, "save_password_recovery_session", None)
        self.assertTrue(callable(save_session), "协议会话应在执行围栏事务内保存")
        password_setup_service_passwordsetupstoretests_cases1_scenario.session_write_checks_current_execution_and_preserves_candidate_database_4(self.owner)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "operation_execution_mismatch"):
            save_session(cp.recovery_id, **self.owner, access_token="stale-token",
                         session_info=matching_session(self.email, "stale-token"))
        self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_session_write_keeps_unrelated_fields_without_confirming_password(self):
        cp = self.prepare()
        save_session = getattr(store, "save_password_recovery_session", None)
        self.assertTrue(callable(save_session), "协议会话应在执行围栏事务内保存")
        save_session(cp.recovery_id, **self.owner, access_token="fresh-token", session_info=matching_session(self.email))
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual("mail-only-password", account["password"])
        self.assertEqual(42, self.extra()["preserved"])
        self.assertNotIn("account_password", self.extra())
        self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)
