"""Sub2API 账号级巡检历史按已证实的工作区凭证归属。"""

from unittest.mock import patch

from core.integrations.sub2api import automatic_sync, monitor
from core.operations import task_gateway
from core.storage import postgres, records, sub2api as store, sub2api_monitor as monitor_store
from core.storage.sub2api_passive import reconcile_inactive_target
from tests.support_pg import PostgresTestCase


class Sub2ApiWorkspaceAssociationTests(PostgresTestCase):
    backend = "workspace-fixture"
    email = "workspace-association@example.test"

    def setUp(self):
        self.account = records.insert_row(records.ACCOUNTS, {"email": self.email})

    def _credential(self, name, workspace=None, user=None):
        content = {"email": self.email, "access_token": f"fixture-{name}", "refresh_token": "fixture-rt"}
        if workspace:
            content["account_id"] = workspace
        if user:
            content["user_id"] = user
        credential = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": f"{name}.json", "email": self.email, "content": content,
        })
        return credential, store.credential_generation(content)

    def _link(self, credential, generation, target):
        self.assertTrue(store.confirm_sync(
            credential_id=credential, backend=self.backend, generation=generation, remote_account_id=target,
            count_upload=True,
        ))

    def _repair(self, targets, **fields):
        store.save_repair(self.backend, self.account, stage="sync_wait", remote_account_ids=targets, **fields)

    def _targets(self, credential):
        return store.association_policy(credential, self.backend)["remote_account_ids"]

    def _candidates(self):
        return {(row["credential_id"], row["remote_account_id"]) for row in store.list_association_targets(self.backend)}

    def test_previous_repair_keeps_original_workspace_when_new_free_credential_is_added(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._link(team, generation, 1560)
        self._repair([1548], source_generation=generation)
        free, _ = self._credential("free", "fixture-free", "fixture-member")

        self.assertEqual([], self._targets(free))
        self.assertEqual([1548, 1560], self._targets(team))
        self.assertEqual({(team, 1548), (team, 1560)}, self._candidates())

    def test_generation_proof_is_not_transferred_to_another_member(self):
        first, generation = self._credential("first", "fixture-team", "fixture-member-a")
        second, _ = self._credential("second", "fixture-team", "fixture-member-b")
        self._repair([1548], source_generation=generation)

        self.assertEqual([], self._targets(second))
        self.assertEqual([1548], self._targets(first))
        self.assertEqual({(first, 1548)}, self._candidates())

    def test_repair_requires_workspace_and_local_ownership_evidence(self):
        unknown, generation = self._credential("unknown")
        self._repair([1548], source_generation=generation)
        self.assertEqual([], self._targets(unknown))
        self.assertEqual(set(), self._candidates())

        known, _ = self._credential("known", "fixture-team")
        self._repair([1548], source_generation="unknown-generation")
        self.assertEqual([], self._targets(known))
        self.assertEqual(set(), self._candidates())

    def test_direct_target_provenance_wins_over_repair_generation_for_other_workspace(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._link(team, generation, 1548)
        free, generation = self._credential("free", "fixture-free", "fixture-member")
        self._link(free, generation, 1550)
        self._repair([1548, 1550, 1551], source_generation=generation)

        self.assertEqual([1548], self._targets(team))
        self.assertEqual([1550], self._targets(free))
        self.assertEqual({(team, 1548), (free, 1550)}, self._candidates())

    def test_remote_delete_cannot_attach_tombstone_through_other_workspace_repair(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        records.patch_row(records.ACCOUNTS, self.account, {
            "extra_json": {"sub2api_account_id": 1548, "sub2api_backend_identity": self.backend},
        })
        free, generation = self._credential("free", "fixture-free", "fixture-member")

        self.assertFalse(store.disconnect_target(free, self.backend, 1548, generation=generation))
        self.assertEqual({"disconnected": False, "remote_account_ids": []}, store.association_policy(free, self.backend))
        self.assertEqual([1548], self._targets(team))

    def test_passive_replacement_cannot_use_newest_credential_from_other_workspace(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        free, generation = self._credential("free", "fixture-free", "fixture-member")

        self.assertFalse(reconcile_inactive_target(
            free, self.backend, 1548, 1555, generation=generation, credentials_confirmed=True,
        ))
        self.assertEqual([1548], self._targets(team))


    def test_monitor_continuation_queues_original_workspace_from_storage_snapshot(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        self._credential("free", "fixture-free", "fixture-member")
        with (
            patch.object(monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(monitor.client, "configured_backend_identity", return_value=self.backend),
            patch.object(monitor.client, "configured_monitor_group_ids", return_value=[]),
            patch.object(monitor.client, "list_configured_error_accounts", side_effect=AssertionError("unexpected remote")),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            monitor._run_once(continuation_only=True)

        self.assertEqual([(team, 1548)], [
            (row["credential_id"], row["remote_account_id"]) for row in store.list_jobs(backend=self.backend)
        ])

    def test_oauth_follow_up_refuses_repair_ids_for_different_workspace(self):
        _, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        free, _ = self._credential("free", "fixture-free", "fixture-member")
        with patch.object(automatic_sync.jobs, "queue_sync", return_value={"accepted": True}) as queue:
            result = automatic_sync.queue_associated_targets(
                "free.json", free, self.backend, remote_account_ids=[1548], trigger="sub2api_monitor",
            )

        self.assertEqual("sub2api_credential_identity_mismatch", result.get("reason_code"))
        queue.assert_not_called()


    def test_remote_scan_proves_team_owner_and_keeps_it_when_token_rotates(self):
        team, _ = self._credential("team", "fixture-team", "fixture-member")
        free, _ = self._credential("free", "fixture-free", "fixture-member")
        remote = [{"id": 1548, "email": self.email, "error_message": "401 unauthorized", "credentials": {
            "email": self.email, "chatgpt_account_id": "fixture-team", "chatgpt_user_id": "fixture-member",
        }}]
        with (
            patch.object(monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(monitor.client, "configured_backend_identity", return_value=self.backend),
            patch.object(monitor.client, "configured_monitor_group_ids", return_value=[]),
            patch.object(monitor.client, "list_configured_error_accounts", return_value=remote),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            monitor._run_once()
        self.assertEqual([1548], self._targets(team))
        self.assertEqual([], self._targets(free))

        credential = records.get_row(records.CODEX_CREDENTIALS, team)
        records.patch_row(records.CODEX_CREDENTIALS, team, {
            "content": {**credential["content"], "access_token": "fixture-team-rotated"},
        })
        self.assertEqual([1548], self._targets(team))
        with patch.object(automatic_sync.jobs, "queue_sync", return_value={"accepted": True}) as queue:
            result = automatic_sync.queue_associated_targets(
                "team.json", team, self.backend, remote_account_ids=[1548], trigger="sub2api_monitor",
            )
        self.assertTrue(result["pending"])
        queue.assert_called_once()

    def test_mixed_workspace_repair_keeps_each_owner_and_does_not_queue_the_combined_targets(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._link(team, generation, 1548)
        free, generation = self._credential("free", "fixture-free", "fixture-member")
        self._link(free, generation, 1550)
        self._repair([1548, 1550], source_generation=generation)
        before = store.list_jobs(backend=self.backend)

        with (
            patch.object(monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(monitor.client, "configured_backend_identity", return_value=self.backend),
            patch.object(monitor.client, "configured_monitor_group_ids", return_value=[]),
            patch.object(monitor.client, "list_configured_error_accounts", side_effect=AssertionError("unexpected remote")),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            result = monitor._run_once(continuation_only=True)
        self.assertEqual(1, result["reasons"]["sub2api_credential_identity_mismatch"])
        self.assertEqual(before, store.list_jobs(backend=self.backend))
        self.assertEqual([1548, 1550], store.get_repair(self.backend, self.account)["remote_account_ids"])


    def test_blocked_target_job_cannot_override_original_repair_generation(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        free, generation = self._credential("free", "fixture-free", "fixture-member")
        job = store.queue(
            "free.json", backend=self.backend, generation=generation, account_id=self.account,
            email=self.email, credential_id=free, remote_account_ids=[1548], trigger="sub2api_monitor",
        )[0]
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {store._table()} SET status='blocked_credential_identity' WHERE id=%s", (job["id"],))

        self.assertEqual([1548], self._targets(team))
        self.assertEqual([], self._targets(free))
        self.assertEqual({(team, 1548)}, self._candidates())

    def test_fresh_scan_with_email_only_does_not_start_or_record_repair(self):
        self._credential("legacy")
        remote = [{"id": 1548, "email": self.email, "error_message": "401 unauthorized"}]
        records.patch_row(records.ACCOUNTS, self.account, {"extra_json": {"account_password": "fixture-password"}})
        with (
            patch.object(monitor._cfg, "SUB2API_MONITOR_ENABLED", True),
            patch.object(monitor.client, "configured_backend_identity", return_value=self.backend),
            patch.object(monitor.client, "configured_monitor_group_ids", return_value=[]),
            patch.object(monitor.client, "list_configured_error_accounts", return_value=remote),
            patch.object(monitor.operation_service, "_deployment_unavailable", return_value=None),
            patch.object(monitor.operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(task_gateway, "notify_dispatch"),
        ):
            result = monitor._run_once()

        self.assertIsNone(store.get_repair(self.backend, self.account))
        self.assertEqual(0, result["reauth_queued"])
        self.assertEqual(1, result["reasons"]["sub2api_credential_identity_mismatch"])


    def test_legacy_filename_job_does_not_follow_different_generation(self):
        free, generation = self._credential("current", "fixture-free", "fixture-member")
        job = store.queue(
            "current.json", backend=self.backend, generation="old-team-generation", account_id=self.account,
            email=self.email, remote_account_ids=[1548], trigger="manual",
        )[0]
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {store._table()} SET status='success' WHERE id=%s", (job["id"],))

        self.assertEqual(set(), self._candidates())
        self.assertFalse(store.disconnect_target(free, self.backend, 1548, generation=generation))
        self.assertFalse(store.association_policy(free, self.backend)["disconnected"])

    def test_existing_primary_and_confirmed_job_do_not_follow_same_row_to_new_workspace(self):
        credential, generation = self._credential("current", "fixture-team", "fixture-member")
        self._link(credential, generation, 1560)
        row = records.get_row(records.CODEX_CREDENTIALS, credential)
        new_content = {**row["content"], "account_id": "fixture-free", "access_token": "fixture-new"}
        records.patch_row(records.CODEX_CREDENTIALS, credential, {"content": new_content})

        self.assertEqual([], self._targets(credential))
        self.assertEqual(set(), self._candidates())
        self.assertFalse(store.disconnect_target(
            credential, self.backend, 1560, generation=store.credential_generation(new_content),
        ))

    def test_monitor_follow_up_uses_proven_row_when_filename_is_reused(self):
        team, generation = self._credential("team", "fixture-team", "fixture-member")
        self._repair([1548], source_generation=generation)
        queue = automatic_sync.jobs.queue_sync

        def reuse_filename(*args, **kwargs):
            records.patch_row(records.CODEX_CREDENTIALS, team, {"filename": "renamed-team.json"})
            self._credential("team", "fixture-free", "fixture-member")
            return queue(*args, **kwargs)

        with (
            patch.object(automatic_sync.jobs, "queue_sync", side_effect=reuse_filename),
            patch.object(automatic_sync.jobs, "enqueue_due"),
        ):
            automatic_sync.queue_associated_targets(
                "team.json", team, self.backend, remote_account_ids=[1548], trigger="sub2api_monitor",
            )
        self.assertEqual([(team, 1548)], [
            (row["credential_id"], row["remote_account_id"]) for row in store.list_jobs(backend=self.backend)
        ])

    def test_collection_rejects_intent_if_same_row_changed_workspace(self):
        store.init()
        credential, generation = self._credential("current", "fixture-team", "fixture-member")
        row = records.get_row(records.CODEX_CREDENTIALS, credential)
        records.patch_row(records.CODEX_CREDENTIALS, credential, {
            "content": {**row["content"], "account_id": "fixture-free", "access_token": "fixture-free"},
        })
        with records.transaction() as conn:
            monitor_store.queue_sync_many(conn, self.backend, [{
                "account_id": self.account, "email": self.email, "filename": "current.json",
                "credential_id": credential, "generation": generation, "remote_account_ids": [1560],
                "credential_scope": {"email": self.email, "account_id": "fixture-team", "user_id": "fixture-member"},
            }])
        self.assertEqual([], store.list_jobs(backend=self.backend))
