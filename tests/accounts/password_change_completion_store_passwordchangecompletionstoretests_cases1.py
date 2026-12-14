from __future__ import annotations
import json
from core.storage.accounts import password_recovery as store
from core.storage.accounts import protocol_sessions
from tests.storage_support import account_record_fixtures
from tests.accounts.password_completion_samples import matching_session, protocol_session

"""已确认密码变更的私有收尾检查点与协议会话事务测试。"""






class PasswordChangeCompletionStoreTestsCases1:
    def test_confirmed_pending_can_be_taken_over_but_pending_resume_stays_pending_only(self):
        account_record_fixtures.update_account(self.account_id, {
            "last_password_auth_status": "change_required", "last_auth_error_code": "password_change_required",
            "live_check_error": "password_change_required",
        })
        checkpoint = self.prepare_confirmed_pending()
        self.assertTrue(checkpoint.completion_pending)
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("accepted", account["last_password_auth_status"])
        self.assertEqual("", account["last_auth_error_code"])
        self.assertIsNone(store.resume_password_recovery(**self.owner))

        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_manual_password_change(**self.owner)

        self.assertEqual(checkpoint.recovery_id, resumed.recovery_id)
        self.assertEqual("new-password", resumed.password)
        self.assertTrue(resumed.completion_pending)
        self.assertNotEqual(checkpoint.version, resumed.version)

    def test_manual_resume_does_not_select_password_add_or_non_pending_recovery(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner,
            candidate_factory=lambda: "new-password",
            intent="password_add",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="started",
        )
        store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="confirmed",
            confirmation="password_add_response",
        )
        self.end_owner()
        self.owner = self.make_owner()

        self.assertIsNone(store.resume_manual_password_change(**self.owner))

    def test_legacy_confirmed_recovery_without_p1_marker_is_not_completed_resume(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner,
            candidate_factory=lambda: "new-password",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="started",
        )
        store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="confirmed",
            confirmation="password_change_response",
        )
        self.end_owner()
        self.owner = self.make_owner()
        self.assertIsNone(store.resume_manual_password_change(**self.owner))

    def test_manual_resume_rejects_active_old_run_and_current_password_conflict(self):
        self.prepare_confirmed_pending()
        replacement = self.make_owner("password_change_recovery")
        with self.assertRaisesRegex(store.PasswordRecoveryError, "owner_active"):
            store.resume_manual_password_change(**replacement)

        self.end_owner()
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "other-password"}),
            "password": "other-password",
        })
        self.owner = replacement
        with self.assertRaisesRegex(store.PasswordRecoveryError, "password_conflict"):
            store.resume_manual_password_change(**self.owner)

    def test_save_and_complete_manual_password_change_are_atomic_and_clear_pending_marker(self):
        self.prepare_confirmed_pending()
        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_manual_password_change(**self.owner)

        store.save_manual_password_change_session(
            resumed.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
            auth_method="session_cookie",
        )
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("fresh-token", account["access_token"])
        self.assertEqual(protocol_session(), protocol_sessions.load_session(self.account_id, self.email))

        completed = store.complete_manual_password_change(
            resumed.recovery_id,
            **self.owner,
            expected_version=resumed.version,
            access_token="fresh-token",
        )
        self.assertFalse(completed.completion_pending)
        self.assertEqual(resumed.version + 1, completed.version)
        resumed_after_completion = store.resume_manual_password_change(**self.owner)
        self.assertEqual(completed.recovery_id, resumed_after_completion.recovery_id)
        self.assertFalse(resumed_after_completion.completion_pending)

    def test_manual_session_save_preserves_registration_progress(self):
        extra = {
            "account_password": "old-password",
            "registration_checkpoint": "session_pending",
            "registration_pending_reason": "fixture-pending",
            "preserved": 42,
        }
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps(extra),
        })
        checkpoint = self.prepare_confirmed_pending()
        before = account_record_fixtures.snapshot_account(self.account_id)["extra_json"]

        store.save_manual_password_change_session(
            checkpoint.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
        )

        after = account_record_fixtures.snapshot_account(self.account_id)["extra_json"]
        self.assertEqual(before, after)

    def test_same_durable_task_resumes_completed_checkpoint_but_new_task_does_not(self):
        checkpoint = self.prepare_confirmed_pending()
        task_id_a = self.operation_task_id(self.owner["operation_run_id"])
        self.end_owner()
        self.owner = self.make_owner()
        resumed_b = store.resume_manual_password_change(**self.owner)
        self.assertTrue(resumed_b.completion_pending)
        store.save_manual_password_change_session(
            resumed_b.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
        )
        completed_b = store.complete_manual_password_change(
            resumed_b.recovery_id,
            **self.owner,
            expected_version=resumed_b.version,
            access_token="fresh-token",
        )
        self.assertFalse(completed_b.completion_pending)

        self.end_owner()
        self.owner = self.make_owner(task_id=task_id_a)
        resumed_a = store.resume_manual_password_change(**self.owner)
        self.assertIsNotNone(resumed_a)
        self.assertFalse(resumed_a.completion_pending)
        self.assertEqual("confirmed", resumed_a.state)

        self.end_owner()
        self.owner = self.make_owner()
        self.assertIsNone(store.resume_manual_password_change(**self.owner))
