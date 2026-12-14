from __future__ import annotations
from core.storage.accounts import password_recovery as store
from core.storage.accounts import protocol_sessions
from tests.storage_support import password_change_completion_store_passwordchangecompletionstoretests_cases2_scenario
from tests.accounts.password_completion_samples import matching_session, protocol_session

"""已确认密码变更的私有收尾检查点与协议会话事务测试。"""






class PasswordChangeCompletionStoreTestsCases2:
    def test_unknown_candidate_keeps_original_task_for_a_retry_after_b_completes(self):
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
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="unknown",
        )
        task_id_a = self.operation_task_id(self.owner["operation_run_id"])

        self.end_owner()
        self.owner = self.make_owner()
        resumed_b = store.resume_password_recovery(**self.owner, intent="password_change")
        self.assertEqual(checkpoint.recovery_id, resumed_b.recovery_id)
        self.assertIn(task_id_a, self.completion_task_ids(checkpoint.recovery_id))
        confirmed_b = store.transition_password_recovery(
            resumed_b.recovery_id,
            **self.owner,
            expected_version=resumed_b.version,
            state="confirmed",
            confirmation="password_change_response",
            completion_pending=True,
        )
        store.save_manual_password_change_session(
            confirmed_b.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
        )
        completed_b = store.complete_manual_password_change(
            confirmed_b.recovery_id,
            **self.owner,
            expected_version=confirmed_b.version,
            access_token="fresh-token",
        )
        self.assertFalse(completed_b.completion_pending)

        self.end_owner()
        self.owner = self.make_owner(task_id=task_id_a)
        resumed_a = store.resume_manual_password_change(**self.owner)
        self.assertEqual(completed_b.recovery_id, resumed_a.recovery_id)
        self.assertFalse(resumed_a.completion_pending)

    def test_confirmed_retry_cannot_change_pending_marker_or_bypass_version(self):
        checkpoint = self.prepare_confirmed_pending()
        unchanged = store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="confirmed",
            confirmation="password_change_response",
            completion_pending=False,
        )
        self.assertTrue(unchanged.completion_pending)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "version_conflict"):
            store.transition_password_recovery(
                checkpoint.recovery_id,
                **self.owner,
                expected_version=checkpoint.version - 1,
                state="confirmed",
                confirmation="password_change_response",
                completion_pending=True,
            )
        self.assertTrue(store.get_password_recovery(checkpoint.recovery_id, **self.owner).completion_pending)

    def test_legacy_unknown_takeover_preserves_original_task_without_metadata(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version, state="started",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version, state="unknown",
        )
        task_a = self.operation_task_id(self.owner["operation_run_id"])
        cipher, _ = store._cipher()
        password_change_completion_store_passwordchangecompletionstoretests_cases2_scenario.legacy_unknown_takeover_preserves_original_task_without_metadata_database_6(checkpoint, cipher)
        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_password_recovery(**self.owner, intent="password_change")
        self.assertEqual(
            {task_a, self.operation_task_id(self.owner["operation_run_id"])},
            set(self.completion_task_ids(checkpoint.recovery_id)),
        )
        confirmed = store.transition_password_recovery(
            resumed.recovery_id, **self.owner, expected_version=resumed.version,
            state="confirmed", confirmation="password_change_response", completion_pending=True,
        )
        self.complete_checkpoint(confirmed)
        self.end_owner()
        self.owner = self.make_owner(task_id=task_a)
        recovered = store.resume_manual_password_change(**self.owner)
        self.assertEqual(checkpoint.recovery_id, recovered.recovery_id)
        self.assertFalse(recovered.completion_pending)

    def test_old_completed_task_does_not_take_over_later_candidate_or_pending_completion(self):
        first = self.prepare_confirmed_pending()
        task_a = self.operation_task_id(self.owner["operation_run_id"])
        self.complete_checkpoint(first)
        self.end_owner()
        self.owner = self.make_owner()
        task_b = self.operation_task_id(self.owner["operation_run_id"])
        second = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "later-password",
        )
        second = store.transition_password_recovery(
            second.recovery_id, **self.owner, expected_version=second.version, state="started",
        )
        second = store.transition_password_recovery(
            second.recovery_id, **self.owner, expected_version=second.version, state="unknown",
        )
        self.end_owner()
        self.owner = self.make_owner(task_id=task_a)
        recovered_a = store.resume_manual_password_change(**self.owner)
        self.assertEqual(first.recovery_id, recovered_a.recovery_id)
        self.assertFalse(recovered_a.completion_pending)
        self.end_owner()
        self.owner = self.make_owner(task_id=task_b)
        recovered_b = store.resume_password_recovery(**self.owner, intent="password_change")
        store.transition_password_recovery(
            recovered_b.recovery_id, **self.owner, expected_version=recovered_b.version,
            state="confirmed", confirmation="password_change_response", completion_pending=True,
        )
        self.end_owner()
        self.owner = self.make_owner(task_id=task_a)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "password_conflict"):
            store.resume_manual_password_change(**self.owner)

    def test_manual_session_requires_chatgpt_session_token_cookie(self):
        checkpoint = self.prepare_confirmed_pending()
        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_manual_password_change(**self.owner)
        invalid = protocol_session()
        invalid["cookies"] = [{
            "name": "oai-did",
            "value": "fixture-device",
            "domain": "chatgpt.com",
            "path": "/",
        }]
        with self.assertRaisesRegex(store.PasswordRecoveryError, "protocol_session_invalid"):
            store.save_manual_password_change_session(
                resumed.recovery_id,
                **self.owner,
                access_token="fresh-token",
                session_info=matching_session(self.email),
                protocol_session=invalid,
            )
        self.assertTrue(store.get_password_recovery(resumed.recovery_id, **self.owner).completion_pending)

    def test_replaced_private_protocol_cache_keeps_completion_pending(self):
        checkpoint = self.prepare_confirmed_pending()
        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_manual_password_change(**self.owner)
        store.save_manual_password_change_session(
            resumed.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
        )
        replaced = protocol_session()
        replaced["cookies"][0]["value"] = "replacement-cookie"
        protocol_sessions.save_session(self.account_id, self.email, replaced)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "protocol_session_digest_mismatch"):
            store.complete_manual_password_change(
                resumed.recovery_id,
                **self.owner,
                expected_version=resumed.version,
                access_token="fresh-token",
            )
        self.assertTrue(store.get_password_recovery(resumed.recovery_id, **self.owner).completion_pending)

    def test_complete_rejects_version_or_token_conflict_without_clearing_pending(self):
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
        )

        for kwargs, code in (
            ({"expected_version": resumed.version - 1, "access_token": "fresh-token"}, "version_conflict"),
            ({"expected_version": resumed.version, "access_token": "stale-token"}, "session_token_conflict"),
        ):
            with self.subTest(code=code), self.assertRaisesRegex(store.PasswordRecoveryError, code):
                store.complete_manual_password_change(resumed.recovery_id, **self.owner, **kwargs)
            self.assertTrue(store.get_password_recovery(resumed.recovery_id, **self.owner).completion_pending)
