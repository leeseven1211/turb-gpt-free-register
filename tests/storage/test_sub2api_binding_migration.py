"""Sub2API 关联身份的旧表迁移、准确代际和同身份找回。"""

from unittest.mock import patch

from core.integrations.sub2api import jobs
from core.storage import sub2api as store
from core.storage import sub2api_schema
from core.storage.sub2api_repair_ownership import credential_scope, monitor_associated_targets, source_credential
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import sub2api_bindings


class Sub2ApiBindingMigrationTests(PostgresTestCase):
    backend = "binding-fixture"
    email = "binding-fixture@example.test"

    def setUp(self):
        self.account = record_fixtures.create_account({"email": self.email})

    def _save(self, filename, token):
        content = {"email": self.email, "account_id": "fixture-team", "user_id": "fixture-member",
                   "access_token": token}
        credential = record_fixtures.create_codex_credential({
            "email": self.email, "filename": filename, "content": content,
        })
        return credential, content

    def test_legacy_schema_without_binding_column_keeps_only_generation_matched_success(self):
        credential, content = self._save("fixture.json", "old-token")
        self.assertTrue(store.confirm_sync(
            credential_id=credential, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=1548, count_upload=True,
        ))
        sub2api_bindings.remove_legacy_scope_column()
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
            store.init()
        self.assertIsNone(store.list_jobs(backend=self.backend)[0]["credential_scope"])
        self.assertEqual([1548], store.association_policy(credential, self.backend)["remote_account_ids"])

        record_fixtures.update_codex_credential(credential, {
            "content": {**content, "account_id": "fixture-free", "access_token": "changed-token"},
        })
        self.assertEqual([], store.association_policy(credential, self.backend)["remote_account_ids"])

    def test_confirmed_target_stays_bound_after_same_workspace_token_rotation(self):
        credential, content = self._save("fixture.json", "old-token")
        self.assertTrue(store.confirm_sync(
            credential_id=credential, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=1548, count_upload=True,
        ))
        record_fixtures.update_codex_credential(credential, {"content": {**content, "access_token": "new-token"}})

        self.assertEqual([1548], store.association_policy(credential, self.backend)["remote_account_ids"])
        self.assertEqual({"account_id": "fixture-team", "email": self.email, "user_id": "fixture-member"},
                         store.list_jobs(backend=self.backend)[0]["credential_scope"])

    def test_unique_same_workspace_and_member_can_find_source_after_deletion_of_old_row(self):
        old, _ = self._save("old.json", "old-token")
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=[1548],
                          source_credential={"credential_id": old, "account_id": "fixture-team", "email": self.email,
                                             "user_id": "fixture-member", "targets": [1548]})
        sub2api_bindings.delete_codex_credential(old)
        replacement, _ = self._save("replacement.json", "replacement-token")

        self.assertEqual([1548], store.association_policy(replacement, self.backend)["remote_account_ids"])
        self._save("ambiguous.json", "other-token")
        self.assertEqual([], store.association_policy(replacement, self.backend)["remote_account_ids"])

    def test_collection_binding_survives_same_identity_token_rotation(self):
        credential, content = self._save("fixture.json", "old-token")
        row = record_fixtures.snapshot_codex_credential(credential)
        intent = {"credential_id": credential, "filename": row["filename"], "email": self.email,
                  "account_id": self.account, "generation": store.credential_generation(content),
                  "credential_scope": credential_scope(row), "remote_account_ids": [1548]}
        store.init()
        sub2api_bindings.queue_monitor_intent(self.backend, intent)
        record_fixtures.update_codex_credential(credential, {"content": {**content, "access_token": "rotated-token"}})

        pending, = store.list_jobs(backend=self.backend)
        self.assertEqual("fixture-team", jobs._checked_reference(pending)["content"]["account_id"])
        self.assertEqual(intent["credential_scope"], pending["credential_scope"])

    def test_unconfirmed_job_cannot_disconnect_another_workspaces_target(self):
        team, content = self._save("team.json", "team-token")
        generation = store.credential_generation(content)
        self.assertTrue(store.confirm_sync(credential_id=team, backend=self.backend, generation=generation,
                                          remote_account_id=1560, count_upload=True))
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=[1560],
                          source_generation=generation)
        free_content = {**content, "account_id": "fixture-free", "access_token": "free-token"}
        free = record_fixtures.create_codex_credential({
            "email": self.email, "filename": "free.json", "content": free_content,
        })
        store.queue("free.json", backend=self.backend, generation=store.credential_generation(free_content),
                    account_id=self.account, credential_id=free, email=self.email, remote_account_ids=[1560])

        self.assertFalse(store.disconnect_target(free, self.backend, 1560,
                                                generation=store.credential_generation(free_content)))
        self.assertEqual([1560], store.get_repair(self.backend, self.account)["remote_account_ids"])
        self.assertFalse(store.association_policy(free, self.backend)["disconnected"])

    def test_incomplete_source_snapshot_requires_original_token_generation(self):
        content = {"email": self.email, "access_token": "old-opaque-token"}
        credential = record_fixtures.create_codex_credential({
            "email": self.email, "filename": "legacy.json", "content": content,
        })
        row = record_fixtures.snapshot_codex_credential(credential)
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=[1548],
                          source_credential=source_credential(row, [1548]))
        self.assertEqual({1548}, monitor_associated_targets(credential, self.backend))

        record_fixtures.update_codex_credential(credential, {"content": {**content, "access_token": "other-token"}})
        self.assertEqual(set(), monitor_associated_targets(credential, self.backend))
