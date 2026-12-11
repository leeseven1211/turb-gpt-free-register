"""Sub2API 关联身份的旧表迁移、准确代际和同身份找回。"""

from unittest.mock import patch

from psycopg.rows import dict_row

from core.integrations.sub2api import jobs
from core.storage import postgres, records, sub2api as store, sub2api_monitor as monitor_store
from core.storage import sub2api_schema
from core.storage.sub2api_repair_ownership import credential_scope, monitor_associated_targets, source_credential
from tests.support_pg import PostgresTestCase


class Sub2ApiBindingMigrationTests(PostgresTestCase):
    backend = "binding-fixture"
    email = "binding-fixture@example.test"

    def setUp(self):
        self.account = records.insert_row(records.ACCOUNTS, {"email": self.email})

    def _save(self, filename, token):
        content = {"email": self.email, "account_id": "fixture-team", "user_id": "fixture-member",
                   "access_token": token}
        credential = records.insert_row(records.CODEX_CREDENTIALS, {
            "email": self.email, "filename": filename, "content": content,
        })
        return credential, content

    def test_legacy_schema_without_binding_column_keeps_only_generation_matched_success(self):
        credential, content = self._save("fixture.json", "old-token")
        self.assertTrue(store.confirm_sync(
            credential_id=credential, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=1548, count_upload=True,
        ))
        with postgres.connect() as conn:
            conn.execute(f"ALTER TABLE {store._table()} DROP COLUMN credential_scope")
        with patch.object(sub2api_schema, "_READY", set()):
            store.init()
            store.init()
        self.assertIsNone(store.list_jobs(backend=self.backend)[0]["credential_scope"])
        self.assertEqual([1548], store.association_policy(credential, self.backend)["remote_account_ids"])

        records.patch_row(records.CODEX_CREDENTIALS, credential, {
            "content": {**content, "account_id": "fixture-free", "access_token": "changed-token"},
        })
        self.assertEqual([], store.association_policy(credential, self.backend)["remote_account_ids"])

    def test_confirmed_target_stays_bound_after_same_workspace_token_rotation(self):
        credential, content = self._save("fixture.json", "old-token")
        self.assertTrue(store.confirm_sync(
            credential_id=credential, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=1548, count_upload=True,
        ))
        records.patch_row(records.CODEX_CREDENTIALS, credential, {"content": {**content, "access_token": "new-token"}})

        self.assertEqual([1548], store.association_policy(credential, self.backend)["remote_account_ids"])
        self.assertEqual({"account_id": "fixture-team", "email": self.email, "user_id": "fixture-member"},
                         store.list_jobs(backend=self.backend)[0]["credential_scope"])

    def test_unique_same_workspace_and_member_can_find_source_after_deletion_of_old_row(self):
        old, _ = self._save("old.json", "old-token")
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=[1548],
                          source_credential={"credential_id": old, "account_id": "fixture-team", "email": self.email,
                                             "user_id": "fixture-member", "targets": [1548]})
        records.delete_rows(records.CODEX_CREDENTIALS, [old])
        replacement, _ = self._save("replacement.json", "replacement-token")

        self.assertEqual([1548], store.association_policy(replacement, self.backend)["remote_account_ids"])
        self._save("ambiguous.json", "other-token")
        self.assertEqual([], store.association_policy(replacement, self.backend)["remote_account_ids"])

    def test_collection_binding_survives_same_identity_token_rotation(self):
        credential, content = self._save("fixture.json", "old-token")
        row = records.get_row(records.CODEX_CREDENTIALS, credential)
        intent = {"credential_id": credential, "filename": row["filename"], "email": self.email,
                  "account_id": self.account, "generation": store.credential_generation(content),
                  "credential_scope": credential_scope(row), "remote_account_ids": [1548]}
        store.init()
        with postgres.connect(row_factory=dict_row) as conn:
            monitor_store.queue_sync_many(conn, self.backend, [intent])
        records.patch_row(records.CODEX_CREDENTIALS, credential, {"content": {**content, "access_token": "rotated-token"}})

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
        free = records.insert_row(records.CODEX_CREDENTIALS, {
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
        credential = records.insert_row(records.CODEX_CREDENTIALS, {
            "email": self.email, "filename": "legacy.json", "content": content,
        })
        row = records.get_row(records.CODEX_CREDENTIALS, credential)
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=[1548],
                          source_credential=source_credential(row, [1548]))
        self.assertEqual({1548}, monitor_associated_targets(credential, self.backend))

        records.patch_row(records.CODEX_CREDENTIALS, credential, {"content": {**content, "access_token": "other-token"}})
        self.assertEqual(set(), monitor_associated_targets(credential, self.backend))
