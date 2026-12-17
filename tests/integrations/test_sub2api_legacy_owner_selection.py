"""巡检用完整远端身份消解旧补传记录的遗留归属歧义。"""
from copy import deepcopy
import unittest
from unittest.mock import patch

from core.integrations.sub2api import automatic_sync, jobs
from core.integrations.sub2api.monitor_ownership import select_credential
from core.storage import sub2api as store, sub2api_monitor as collection
from core.storage.sub2api_job_model import credential_generation
from core.storage.sub2api_repair_ownership import source_credential
from tests.storage_support import integration_lifecycle, record_fixtures, sub2api_bindings
from tests.support_pg import PostgresTestCase


class Sub2ApiLegacyOwnerSelectionTests(unittest.TestCase):
    backend = "fixture-backend"
    email = "owner@example.test"
    target = 329

    def setUp(self):
        self.team = self._credential(293, "team")
        self.free = self._credential(252, "free")
        self.credentials = [self.team, self.free]
        self.jobs = [self._job(self.team, 41), self._job(self.free, 17, generic=True)]
        self.repair = {"remote_account_ids": [self.target], "source_generation": "old-source-generation"}
        self.remote = [{"id": self.target, "credentials": {
            "email": self.email, "chatgpt_account_id": "fixture-team", "chatgpt_user_id": "fixture-member",
        }}]

    def _credential(self, credential_id, workspace):
        return {"id": credential_id, "filename": f"{workspace}.json", "email": self.email,
                "content": {"email": self.email, "account_id": f"fixture-{workspace}",
                            "user_id": "fixture-member", "access_token": f"fixture-{workspace}-access"}}

    def _job(self, credential, job_id, *, generic=False):
        return {"id": job_id, "backend": self.backend, "credential_id": credential["id"],
                "filename": credential["filename"], "email": self.email, "status": "success",
                "generation": credential_generation(credential["content"]), "credential_scope": None,
                "target_key": 0 if generic else self.target, "remote_account_id": self.target}

    def _select(self, remote=None, targets=None):
        return select_credential(self.backend, self.email, self.credentials, self.jobs, self.repair,
                                 targets or [self.target], self.remote if remote is None else remote)

    def test_exact_remote_identity_selects_team_from_legacy_double_ownership(self):
        self.assertEqual(self.team, self._select())

    def test_remote_team_identity_overrides_only_remaining_legacy_free_owner_after_rotation(self):
        self.team["content"]["access_token"] = "fixture-rotated-team-access"
        self.assertEqual(self.team, self._select())

    def test_snapshot_preserves_selected_owner_without_remote_after_rotation(self):
        self.repair["source_credential"] = source_credential(self.team, [self.target])
        self.team["content"]["access_token"] = "fixture-rotated-access"
        self.assertEqual(self.team, self._select(remote=[]))

    def test_confirmed_team_scope_preserves_owner_with_old_free_history(self):
        self.assertEqual(self.team, self._select())
        self.repair["source_credential"] = source_credential(self.team, [self.target])
        self.jobs[0]["credential_scope"] = {
            "email": self.email, "account_id": "fixture-team", "user_id": "fixture-member",
        }
        self.team["content"]["access_token"] = "fixture-next-access"
        self.assertEqual(self.team, self._select(remote=[]))

    def test_conflicting_scoped_free_job_blocks_snapshot_continuation(self):
        self.repair["source_credential"] = source_credential(self.team, [self.target])
        self.jobs[1]["credential_scope"] = {
            "email": self.email, "account_id": "fixture-free", "user_id": "fixture-member",
        }
        self.assertIsNone(self._select())

    def test_nonempty_job_scope_keeps_legacy_conflict_blocked(self):
        self.jobs[1]["credential_scope"] = {
            "email": self.email, "account_id": "fixture-free", "user_id": "fixture-member",
        }
        self.assertIsNone(self._select())

    def test_complete_snapshot_conflicting_with_remote_is_not_replaced(self):
        self.repair["source_credential"] = source_credential(self.free, [self.target])
        self.assertIsNone(self._select())

    def test_remote_incomplete_identity_does_not_resolve_old_ownership(self):
        for field in ("email", "chatgpt_account_id", "chatgpt_user_id"):
            with self.subTest(field=field):
                remote = deepcopy(self.remote)
                remote[0]["credentials"].pop(field)
                self.assertIsNone(self._select(remote=remote))

    def test_duplicate_same_identity_credentials_do_not_resolve_old_ownership(self):
        duplicate = deepcopy(self.team)
        duplicate.update(id=294, filename="duplicate.json")
        self.credentials.append(duplicate)
        self.assertIsNone(self._select())

    def test_archived_matching_owner_cannot_be_selected(self):
        self.team["archived"] = True
        self.assertIsNone(self._select())

    def test_snapshot_cannot_be_reused_for_a_different_target(self):
        self.repair["source_credential"] = source_credential(self.team, [self.target])
        self.repair["remote_account_ids"] = [330]
        for row in self.jobs:
            row["remote_account_id"] = row["target_key"] = 330
        self.assertIsNone(self._select(remote=[], targets=[330]))

    def test_snapshot_rejects_same_row_that_changed_workspace(self):
        self.repair["source_credential"] = source_credential(self.team, [self.target])
        self.team["content"]["account_id"] = "fixture-other-team"
        self.assertIsNone(self._select(remote=[]))

    def test_snapshot_does_not_transfer_legacy_conflict_to_a_different_credential_id(self):
        self.repair["source_credential"] = {**source_credential(self.team, [self.target]), "credential_id": 999}
        self.assertIsNone(self._select(remote=[]))

    def test_conflicting_scoped_job_on_another_target_does_not_block_this_target(self):
        other = {**self.jobs[1], "target_key": 330, "remote_account_id": 330,
                 "credential_scope": {"email": self.email, "account_id": "fixture-free", "user_id": "fixture-member"}}
        self.jobs.append(other)
        self.assertEqual(self.team, self._select())

    def test_mixed_workspace_targets_cannot_share_one_account_authorization(self):
        self.jobs.extend({**row, "target_key": 330, "remote_account_id": 330} for row in list(self.jobs))
        self.repair["remote_account_ids"] = [self.target, 330]
        other = {"id": 330, "credentials": {
            "email": self.email, "chatgpt_account_id": "fixture-free", "chatgpt_user_id": "fixture-member",
        }}
        self.assertIsNone(self._select(remote=[*self.remote, other], targets=[self.target, 330]))

    def test_cancelled_or_disconnected_legacy_target_is_not_recovered(self):
        for status in ("cancelled", "disconnected", "superseded"):
            with self.subTest(status=status):
                self.jobs[0]["status"] = status
                self.repair["source_credential"] = source_credential(self.team, [self.target])
                self.assertIsNone(self._select())


class Sub2ApiLegacyOwnerLifecycleTests(PostgresTestCase):
    def test_legacy_discovery_snapshot_rotation_and_fixed_target_sync_share_one_owner(self):
        integration_lifecycle.operation_init()
        backend, email, target = "legacy-owner-lifecycle", "legacy-lifecycle@example.test", 329
        account_id = record_fixtures.create_account({"email": email})
        rows = []
        for kind in ("team", "free"):
            content = {"email": email, "account_id": f"fixture-{kind}", "user_id": "fixture-member",
                       "access_token": f"fixture-{kind}-access", "refresh_token": f"fixture-{kind}-refresh"}
            credential_id = record_fixtures.create_codex_credential({
                "filename": f"{kind}.json", "email": email, "content": content,
            })
            self.assertTrue(store.confirm_sync(credential_id=credential_id, backend=backend,
                generation=credential_generation(content), remote_account_id=target, count_upload=False))
            sub2api_bindings.clear_credential_scope(credential_id, target)
            rows.append(record_fixtures.snapshot_codex_credential(credential_id))
        team, free = rows
        store.save_repair(backend, account_id, stage="waiting_manual", remote_account_ids=[target],
                          source_generation="fixture-obsolete-source")
        remote = [{"id": target, "credentials": {
            "email": email, "chatgpt_account_id": "fixture-team", "chatgpt_user_id": "fixture-member",
        }}]
        facts = collection.snapshot(backend, [account_id])
        selected = select_credential(backend, email, facts["credentials"], facts["jobs"],
                                     facts["states"][account_id], [target], remote)
        self.assertEqual(team["id"], selected["id"])
        store.save_repair(backend, account_id, stage="sync_wait",
                          source_credential=source_credential(selected, [target]))
        record_fixtures.update_codex_credential(team["id"], {
            "content": {**team["content"], "access_token": "fixture-new-team-access"},
        })
        with patch.object(jobs, "enqueue_due"):
            result = automatic_sync.queue_associated_targets(
                "team.json", team["id"], backend, remote_account_ids=[target], trigger="sub2api_monitor")
        self.assertEqual("pending", result["status"])
        current = next(row for row in store.list_jobs(backend=backend) if row["credential_id"] == team["id"])
        self.assertEqual("fixture-team", current["credential_scope"]["account_id"])
        facts = collection.snapshot(backend, [account_id])
        selected = select_credential(backend, email, facts["credentials"], facts["jobs"],
                                     facts["states"][account_id], [target], [])
        self.assertEqual(team["id"], selected["id"])
        self.assertNotEqual(free["id"], selected["id"])
