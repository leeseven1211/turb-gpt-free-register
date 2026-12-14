"""未派发的补密码候选只允许交给独立手动改密任务。"""
import json
from unittest.mock import patch

from core.accounts.password_setup import reset
from core.auth.browser.password_recovery import PasswordRecoverySession
from core.storage import postgres as pg
from core.storage.accounts import password_recovery as store
from tests.accounts.test_password_setup_service import PasswordSetupFixture
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class PasswordResetCheckpointHandoffTests(PasswordSetupFixture, PostgresTestCase):
    def reset_owner(self, task_type="password_reset_required"):
        self.end_owner()
        self.owner = self.make_owner(task_type)

    def private_payload(self, recovery_id):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT credential_ciphertext FROM {pg.qualified('account_password_recoveries')} WHERE id=%s",
                (recovery_id,),
            )
            return json.loads(store._cipher()[0].decrypt(cur.fetchone()[0].encode()))

    def test_reset_reuses_unsubmitted_add_candidate_and_keeps_its_origin(self):
        original = self.prepare()
        original_run_id = self.owner["operation_run_id"]
        self.reset_owner()
        session = PasswordRecoverySession(**self.owner)

        self.assertTrue(session.resume(allow_prepared_password_add=True))

        resumed = session.checkpoint
        self.assertEqual(original.recovery_id, resumed.recovery_id)
        self.assertEqual(original.password, resumed.password)
        self.assertEqual("password_change", resumed.intent)
        self.assertEqual("prepared", resumed.state)
        self.assertEqual(self.owner["operation_run_id"], resumed.operation_run_id)
        self.assertEqual({"preserved": 42}, self.extra())
        self.assertEqual("old-token", record_fixtures.snapshot_account(self.account_id)["access_token"])
        self.assertEqual([{
            "intent": "password_add", "state": "prepared", "operation_run_id": original_run_id,
        }], self.private_payload(resumed.recovery_id)["intent_history"])
        session.mark_started()
        session.confirm("password_change_response")
        self.assertEqual("Candidate-pass-42", self.extra()["account_password"])

    def test_explicit_password_change_also_resumes_the_prepared_candidate(self):
        original = self.prepare()
        self.reset_owner("password_change")
        resumed = store.resume_password_recovery(
            **self.owner, intent="password_change", allow_prepared_password_add=True,
        )
        self.assertEqual(original.password, resumed.password)
        self.assertEqual("password_change", resumed.intent)

    def test_reset_entry_continues_to_mailbox_preflight_after_real_store_takeover(self):
        original = self.prepare()
        self.reset_owner()
        with patch.object(reset, "_check_reset_mailbox", side_effect=reset.ProtocolPasswordResetError(
            "password_reset_mailbox_unavailable", "合成邮箱检查失败", stage="mailbox", category="email",
        )):
            result = reset._run_password_reset(
                self.email, execution_fence={
                    "run_id": self.owner["operation_run_id"],
                    "execution_id": self.owner["operation_execution_id"],
                    "lease_token": self.owner["operation_lease_token"],
                }, refresh_before_reset=False, replay_context={"mode": "compatible"},
            )
        self.assertEqual("password_reset_mailbox_unavailable", result["error"])
        self.assertFalse(result["mutation_submitted"])
        self.assertEqual("password_change", self.private_payload(original.recovery_id)["intent"])

    def test_legacy_candidate_without_intent_can_be_adopted_without_replacing_password(self):
        original = self.prepare()
        payload = self.private_payload(original.recovery_id)
        payload.pop("intent")
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {pg.qualified('account_password_recoveries')} SET credential_ciphertext=%s WHERE id=%s",
                (store._cipher()[0].encrypt(json.dumps(payload).encode()).decode(), original.recovery_id),
            )
        self.reset_owner()
        resumed = store.resume_password_recovery(
            **self.owner, intent="password_change", allow_prepared_password_add=True,
        )
        self.assertEqual(original.password, resumed.password)
        self.assertEqual("password_change", resumed.intent)

    def test_ordinary_resume_keeps_add_and_change_separate(self):
        self.prepare()
        self.reset_owner()
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(**self.owner, intent="password_change")

    def test_started_add_candidate_keeps_its_intent_and_password(self):
        original = self.transition(self.prepare(), "started")
        self.reset_owner()
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(
                **self.owner, intent="password_change", allow_prepared_password_add=True,
            )
        payload = self.private_payload(original.recovery_id)
        self.assertEqual("password_add", payload["intent"])
        self.assertEqual(original.password, payload["password"])

    def test_unknown_add_candidate_keeps_its_intent_and_password(self):
        original = self.transition(self.prepare(), "started")
        original = self.transition(original, "unknown")
        self.reset_owner()
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(
                **self.owner, intent="password_change", allow_prepared_password_add=True,
            )
        self.assertEqual("password_add", self.private_payload(original.recovery_id)["intent"])

    def test_active_old_run_prevents_takeover_without_changing_intent(self):
        original = self.prepare()
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {pg.qualified('account_operation_leases')} WHERE account_id=%s", (self.account_id,))
            # 模拟旧执行仍存活但其租约丢失，独立资源族只用于越过建 Run 的防重约束。
            cur.execute(f"UPDATE {pg.qualified('operation_runs')} SET resource_family='fixture_legacy_owner' WHERE id=%s", (self.owner["operation_run_id"],))
        self.owner = self.make_owner("password_reset_required")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "owner_active"):
            store.resume_password_recovery(
                **self.owner, intent="password_change", allow_prepared_password_add=True,
            )
        self.assertEqual("password_add", self.private_payload(original.recovery_id)["intent"])

    def test_supplement_task_cannot_enable_reset_takeover(self):
        original = self.prepare()
        self.reset_owner("account_setup_retry")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_intent_conflict"):
            store.resume_password_recovery(
                **self.owner, intent="password_change", allow_prepared_password_add=True,
            )
        self.assertEqual("password_add", self.private_payload(original.recovery_id)["intent"])

    def test_expired_lease_prevents_takeover_and_preserves_candidate(self):
        original = self.prepare()
        self.reset_owner()
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('account_operation_leases')} SET expires_at=now()-interval '1 second' WHERE account_id=%s", (self.account_id,))
        with self.assertRaisesRegex(store.PasswordRecoveryError, "operation_lease_invalid"):
            store.resume_password_recovery(
                **self.owner, intent="password_change", allow_prepared_password_add=True,
            )
        self.assertEqual(original.password, self.private_payload(original.recovery_id)["password"])
        self.assertEqual("password_add", self.private_payload(original.recovery_id)["intent"])
