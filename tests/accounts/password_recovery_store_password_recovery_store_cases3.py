from __future__ import annotations
import json
import os
import uuid
from unittest.mock import patch
from cryptography.fernet import Fernet
from core.storage import postgres as pg, registration
from core.storage.registration import jobs
from tests.storage_support import account_record_fixtures
from tests.storage_support import password_recovery_store_password_recovery_store_cases3_scenario
from tests.storage_support import password_recovery_store_password_recovery_store_cases3_observations1
from tests.storage_support import password_recovery_store_password_recovery_store_cases3_nested_scenario

"""密码恢复凭据与事务边界的真实隔离 PostgreSQL 验证。"""



class Password_Recovery_StoreCases3:
    def test_replaced_job_uuid_cannot_access_or_advance_checkpoint(self):
        cp = self._prepare()
        run = registration.get_run(self.owner["registration_run_id"])
        account_record_fixtures.update_registration_job(int(run["job_id"]), {"job_uuid": str(uuid.uuid4())})
        for action in (lambda: self.store.get_password_recovery(cp.recovery_id, **self.owner),
                       lambda: self.store.resume_password_recovery(**self.owner),
                       lambda: self._transition(cp, "started")):
            with self.subTest(action=action), self.assertRaisesRegex(
                    self.store.PasswordRecoveryError, "registration_operation_mapping_mismatch"):
                action()

    def test_different_real_registration_run_cannot_access_checkpoint(self):
        cp = self._prepare()
        other = jobs.create_job("outlook")
        jobs.update_job(int(other["id"]), email="other@example.test")
        context = self._start_job_run(other)
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "registration_execution_mismatch"):
            self.store.get_password_recovery(cp.recovery_id, **{
                **self.owner, "registration_run_id": context["run_id"],
            })

    def test_replaced_attempt_execution_cannot_access_checkpoint(self):
        cp = self._prepare()
        password_recovery_store_password_recovery_store_cases3_scenario.replaced_attempt_execution_cannot_access_checkpoint_database_2(self.attempt_id)
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "registration_identity_mismatch"):
            self.store.get_password_recovery(cp.recovery_id, **self.owner)

    def test_wrong_master_key_and_ciphertext_fail_without_exposing_credentials(self):
        cp = self._prepare()
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            with self.assertRaisesRegex(self.store.PasswordRecoveryError, "credential_decryption_failed"):
                self.store.get_password_recovery(cp.recovery_id, **self.owner)
        password_recovery_store_password_recovery_store_cases3_scenario.wrong_master_key_and_ciphertext_fail_without_exposing_credentials_database_3(cp)
        with self.assertRaisesRegex(self.store.PasswordRecoveryError, "credential_decryption_failed"):
            self.store.get_password_recovery(cp.recovery_id, **self.owner)

    def test_new_manual_execution_can_take_over_expired_lease_candidate(self):
        old = self._manual_owner()
        cp = self._transition(self._prepare(old), "started", old)
        password_recovery_store_password_recovery_store_cases3_scenario.new_manual_execution_can_take_over_expired_lease_candidate_database_3(old)
        new = self._manual_owner()
        recovered = self.store.resume_password_recovery(**new)
        self.assertEqual(cp.recovery_id, recovered.recovery_id)
        self.assertEqual(cp.password, recovered.password)
        with self.assertRaises(self.store.PasswordRecoveryError):
            self.store.get_password_recovery(cp.recovery_id, **old)

    def test_database_failure_after_account_update_rolls_back_whole_transaction(self):
        cp = self._transition(self._prepare(), "started")
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"CREATE FUNCTION {pg.qualified('reject_recovery')}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION '测试事务回滚'; END $$")
            cur.execute(f"CREATE TRIGGER reject_recovery BEFORE UPDATE ON {pg.qualified('account_password_recoveries')} FOR EACH ROW EXECUTE FUNCTION {pg.qualified('reject_recovery')}()")
        try:
            with self.assertRaises(self.store.PasswordRecoveryError):
                self._transition(cp, "confirmed", confirmation="candidate_login")
            self.assertEqual("Old-login-1", self._private()["password"])
            self.assertEqual("Old-login-1", json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])["account_password"])
            self.assertEqual("started", self.store.get_password_recovery(cp.recovery_id, **self.owner).state)
        finally:
            password_recovery_store_password_recovery_store_cases3_nested_scenario.database_failure_after_account_update_rolls_back_whole_transaction_database_17()

    def test_missing_key_fails_before_generating_candidate(self):
        calls = []
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": ""}):
            with self.assertRaisesRegex(self.store.PasswordRecoveryError, "encryption_key_missing"):
                self.store.prepare_password_recovery(**self.owner, candidate_factory=lambda: calls.append(1) or "candidate")
        self.assertEqual([], calls)

    def test_pending_survives_operation_history_deletion(self):
        cp = self._prepare()
        observed_1 = password_recovery_store_password_recovery_store_cases3_observations1.pending_survives_operation_history_deletion_observations_2(cp, self.owner)
        self.assertEqual(1, observed_1)

    def test_normal_creation_checkpoint_still_cannot_replace_password(self):
        with self.assertRaisesRegex(ValueError, "拒绝替换"):
            registration.save_password_checkpoint(self.attempt_id, email=self.email, password="New-login-2", state="prepared",
                run_id=self.owner["registration_run_id"], execution_id=self.owner["registration_execution_id"])

    def test_invalid_transition_cannot_confirm_without_explicit_evidence(self):
        cp = self._prepare()
        for state, confirmation in (("confirmed", None), ("confirmed", "page_changed"), ("unknown", None)):
            with self.subTest(state=state, confirmation=confirmation), self.assertRaises(self.store.PasswordRecoveryError):
                self._transition(cp, state, confirmation=confirmation)
