"""完整巡检来源快照覆盖旧无 scope 归属歧义。"""
from unittest import TestCase

from core.storage.sub2api_repair_ownership import repair_owners, source_credential
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures, sub2api_bindings
from core.storage import sub2api as store
from core.storage.sub2api_job_model import credential_generation


class LegacyOwnerSnapshotPureTests(TestCase):
    backend = "snapshot-backend"
    email = "snapshot@example.test"
    target = 329

    def _credential(self, number, workspace, token):
        return {"id": number, "filename": f"{workspace}.json", "email": self.email,
                "content": {"email": self.email, "account_id": workspace,
                            "user_id": "member", "access_token": token}}

    def _job(self, credential, *, scope=None, status="success"):
        return {"id": credential["id"], "backend": self.backend, "credential_id": credential["id"],
                "filename": credential["filename"], "email": self.email, "generation": credential_generation(credential["content"]),
                "credential_scope": scope, "status": status, "target_key": self.target,
                "remote_account_id": self.target}

    def test_snapshot_owner_overrides_only_legacy_double_ownership(self):
        team = self._credential(293, "team", "team-old")
        free = self._credential(252, "free", "free-old")
        repair = {"remote_account_ids": [self.target], "source_credential": source_credential(team, [self.target])}
        self.assertEqual({self.target: 293}, repair_owners(self.backend, repair, [team, free],
                                                            [self._job(team), self._job(free)]))

    def test_snapshot_owner_rejects_newer_conflicting_scope(self):
        team = self._credential(293, "team", "team-old")
        free = self._credential(252, "free", "free-old")
        repair = {"remote_account_ids": [self.target], "source_credential": source_credential(team, [self.target])}
        conflict = {"email": self.email, "account_id": "free", "user_id": "member"}
        self.assertEqual({}, repair_owners(self.backend, repair, [team, free],
                                           [self._job(team), self._job(free, scope=conflict)]))

    def test_snapshot_does_not_override_stopped_or_blocked_history(self):
        team = self._credential(293, "team", "team-old")
        free = self._credential(252, "free", "free-old")
        repair = {"remote_account_ids": [self.target], "source_credential": source_credential(team, [self.target])}
        for status in ("cancelled", "disconnected", "superseded", "blocked_credential_identity"):
            with self.subTest(status=status):
                self.assertEqual({}, repair_owners(self.backend, repair, [team, free],
                                                   [self._job(team, status=status), self._job(free)]))

    def test_legacy_ambiguity_does_not_use_replacement_source_id(self):
        team = self._credential(293, "team", "team-old")
        free = self._credential(252, "free", "free-old")
        snapshot = {**source_credential(team, [self.target]), "credential_id": 999}
        repair = {"remote_account_ids": [self.target], "source_credential": snapshot}
        self.assertEqual({}, repair_owners(self.backend, repair, [team, free],
                                           [self._job(team), self._job(free)]))

    def test_incomplete_snapshot_cannot_override_old_direct_owner(self):
        team = self._credential(293, "team", "team-old")
        free = self._credential(252, "free", "free-old")
        team["content"]["user_id"] = ""
        repair = {"remote_account_ids": [self.target], "source_credential": source_credential(team, [self.target])}
        self.assertEqual({}, repair_owners(self.backend, repair, [team, free],
                                           [self._job(team), self._job(free)]))


class LegacyOwnerSnapshotStorageTests(PostgresTestCase):
    backend = "snapshot-storage-backend"
    email = "snapshot-storage@example.test"
    target = 329

    def test_rotation_keeps_snapshot_owner_and_fixed_target_queue(self):
        account_id = record_fixtures.create_account({"email": self.email})
        rows = []
        for workspace in ("team", "free"):
            content = {"email": self.email, "account_id": f"fixture-{workspace}", "user_id": "fixture-member",
                       "access_token": f"{workspace}-old", "refresh_token": f"{workspace}-refresh"}
            credential_id = record_fixtures.create_codex_credential({
                "filename": f"{workspace}.json", "email": self.email, "content": content,
            })
            generation = credential_generation(content)
            self.assertTrue(store.confirm_sync(credential_id=credential_id, backend=self.backend,
                                               generation=generation, remote_account_id=self.target, count_upload=False))
            sub2api_bindings.clear_credential_scope(credential_id, self.target)
            rows.append((credential_id, content))
        credential_id, content = rows[0]
        store.save_repair(self.backend, account_id, stage="sync_wait", remote_account_ids=[self.target],
                          source_credential=source_credential(record_fixtures.snapshot_codex_credential(credential_id), [self.target]))
        rotated = {**content, "access_token": "new"}
        record_fixtures.update_codex_credential(credential_id, {"content": rotated})
        result = store.association_policy(credential_id, self.backend)
        self.assertEqual([self.target], result["remote_account_ids"])
        row = store.list_jobs(backend=self.backend)[0]
        self.assertIsNone(row["credential_scope"])
        self.assertEqual(credential_id, row["credential_id"])
