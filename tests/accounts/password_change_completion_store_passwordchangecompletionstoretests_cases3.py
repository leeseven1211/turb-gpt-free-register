from __future__ import annotations
from tests.storage_support import internal_value_observations as values
from tests.storage_support import account_business_transaction
from core.storage.accounts import password_recovery as store
from core.storage.accounts import protocol_sessions
from core.storage.accounts import device_snapshots
from tests.accounts.password_completion_samples import matching_session, protocol_session, replay_provenance

"""已确认密码变更的私有收尾检查点与协议会话事务测试。"""






class PasswordChangeCompletionStoreTestsCases3:
    def test_protocol_session_can_join_recovery_transaction_and_roll_back_with_it(self):
        protocol_sessions.init()
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with account_business_transaction.protocol_transaction() as transaction:
                transaction.save_protocol_session(
                    self.account_id,
                    self.email,
                    protocol_session(),
                )
                raise RuntimeError("rollback")
        self.assertIsNone(protocol_sessions.load_session(self.account_id, self.email))

    def test_source_provenance_is_persisted_and_cross_run_resume_requires_same_source(self):
        marker = replay_provenance()
        checkpoint = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
            device_replay_provenance=marker,
        )
        self.assertEqual("protocol_oss_2", checkpoint.device_replay_provenance["driver"])
        self.assertEqual(7, checkpoint.device_replay_provenance["registration_snapshot_id"])

        self.end_owner()
        self.owner = self.make_owner()
        resumed = store.resume_password_recovery(
            **self.owner, intent="password_change", device_replay_provenance=marker,
        )
        self.assertEqual(checkpoint.recovery_id, resumed.recovery_id)
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_source_binding_conflict"):
            store.resume_password_recovery(
                **self.owner, intent="password_change",
                device_replay_provenance={**marker, "snapshot_id": 8},
            )

    def test_legacy_candidate_cannot_be_bound_to_a_new_replay_source(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
        )
        with self.assertRaisesRegex(store.PasswordRecoveryError, "recovery_source_binding_missing"):
            store.resume_password_recovery(
                **self.owner, intent="password_change",
                device_replay_provenance=replay_provenance(),
            )
        self.assertIsNone(checkpoint.device_replay_provenance)

    def test_manual_checkpoint_probe_is_read_only_and_intent_bound(self):
        store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
        )
        self.assertTrue(store.has_manual_password_change_checkpoint(self.account_id, self.email))
        self.assertFalse(store.has_manual_password_change_checkpoint(self.account_id, "other@example.test"))
        self.end_owner()
        self.assertTrue(store.has_manual_password_change_checkpoint(self.account_id, self.email))

    def test_manual_checkpoint_probe_accepts_current_run_and_task_context(self):
        store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
        )
        task_id = self.operation_task_id(self.owner["operation_run_id"])
        self.assertTrue(store.has_manual_password_change_checkpoint(
            self.account_id,
            self.email,
            operation_run_id=self.owner["operation_run_id"],
            operation_execution_id=self.owner["operation_execution_id"],
        ))
        self.assertTrue(store.has_manual_password_change_checkpoint(
            self.account_id,
            self.email,
            task_id=task_id,
        ))

    def test_manual_checkpoint_probe_rejects_mismatched_run_identity(self):
        store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
        )
        with self.assertRaisesRegex(
            store.PasswordRecoveryError,
            "manual_password_change_checkpoint_identity_mismatch",
        ):
            store.has_manual_password_change_checkpoint(
                self.account_id,
                self.email,
                operation_run_id=self.owner["operation_run_id"],
                operation_execution_id="other-execution",
            )

    def test_manual_checkpoint_probe_ignores_legacy_confirmed_checkpoint_without_completion_marker(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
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
        task_id = self.operation_task_id(self.owner["operation_run_id"])
        self.assertFalse(store.has_manual_password_change_checkpoint(
            self.account_id, self.email, task_id=task_id,
        ))

    def test_source_bound_completion_rejects_session_without_replay_marker(self):
        with self.assertRaisesRegex(store.PasswordRecoveryError, "protocol_session_invalid"):
            values.validate_replay_session(
                protocol_session(),
                matching_session(self.email),
                self.owner,
                replay_provenance(),
            )

    def test_manual_checkpoint_probe_ignores_completed_history_for_new_task(self):
        checkpoint = self.prepare_confirmed_pending()
        task_id = self.operation_task_id(self.owner["operation_run_id"])
        self.end_owner()
        self.owner = self.make_owner(task_id=task_id)
        resumed = store.resume_manual_password_change(**self.owner)
        store.save_manual_password_change_session(
            resumed.recovery_id,
            **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=protocol_session(),
        )
        completed = store.complete_manual_password_change(
            resumed.recovery_id,
            **self.owner,
            expected_version=resumed.version,
            access_token="fresh-token",
        )
        self.assertFalse(completed.completion_pending)
        self.assertTrue(store.has_manual_password_change_checkpoint(
            self.account_id,
            self.email,
            task_id=task_id,
        ))
        self.end_owner()
        self.owner = self.make_owner()
        self.assertFalse(store.has_manual_password_change_checkpoint(
            self.account_id,
            self.email,
            operation_run_id=self.owner["operation_run_id"],
            operation_execution_id=self.owner["operation_execution_id"],
        ))

    def test_source_bound_upstream_profile_can_be_saved_without_synthetic_heap_field(self):
        snapshot = {
            "capture_kind": "registration",
            "operation": "registration",
            "registration_driver": "protocol_oss_2",
            "profile_driver": "protocol_oss_2",
            "profile_source": "upstream_registration",
            "kernel_build": {"manifest_sha256": "fixture-build"},
            "generator_version": "fixture-generator",
            "device_id": "fixture-device",
            "emulation": "Chrome149",
            "raw_payload": {"user_agent": "fixture-upstream", "navigator_language": "zh-CN"},
            "captured_fields": ["raw_payload.user_agent", "raw_payload.navigator_language"],
            "http_observation": None,
            "vm_observation": {"status": "observed"},
            "captured_at": "2026-11-28T00:00:00+00:00",
            "observation_status": "complete",
        }
        metadata = device_snapshots.save_snapshot(self.account_id, self.email, snapshot)
        marker = {
            "mode": "strict",
            "profile_driver": "protocol_oss_2",
            "snapshot_id": metadata["id"],
            "snapshot_digest": metadata["digest"],
            "kernel_build": snapshot["kernel_build"],
            "device_id": snapshot["device_id"],
            "generator_version": snapshot["generator_version"],
            "emulation": snapshot["emulation"],
        }
        checkpoint = store.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "new-password",
            device_replay_provenance=marker,
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version,
            state="started",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version,
            state="confirmed", confirmation="password_change_response",
            completion_pending=True,
        )
        private = protocol_session()
        private["browser_profile"] = snapshot["raw_payload"]
        private["_registration_replay"] = {
            "profile_driver": "protocol_oss_2",
            "snapshot_id": metadata["id"],
            "snapshot_digest": metadata["digest"],
            "binding": {
                "account_id": self.account_id,
                "normalized_email": self.email,
            },
            "device_id": snapshot["device_id"],
            "kernel_build": snapshot["kernel_build"],
            "generator_version": snapshot["generator_version"],
            "emulation": snapshot["emulation"],
        }
        store.save_manual_password_change_session(
            checkpoint.recovery_id, **self.owner,
            access_token="fresh-token",
            session_info=matching_session(self.email),
            protocol_session=private,
        )
        self.assertEqual(private, protocol_sessions.load_session(self.account_id, self.email))
