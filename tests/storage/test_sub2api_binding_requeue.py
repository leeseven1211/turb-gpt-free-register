"""覆盖 Sub2API 历史主目标补回、轮换接续和被动替代的身份归属。"""

from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import patch

from core.integrations.sub2api import jobs
from core.storage import postgres, records, sub2api as store
from core.storage import sub2api_schema
from core.storage.sub2api_passive import reconcile_inactive_target
from tests.support_pg import PostgresTestCase


class Sub2ApiBindingRequeueTests(PostgresTestCase):
    backend = "binding-fixture"
    email = "binding-requeue@example.test"

    def setUp(self):
        self.account_id = records.insert_row(records.ACCOUNTS, {"email": self.email})
        for name in ("update_and_enable_configured_account", "upload_and_enable_configured_codex_oauth_credential"):
            self.enterContext(patch.object(jobs.client, name, side_effect=AssertionError("测试不应调用远端")))

    def _save(self, name, workspace="fixture-team"):
        content = {
            "email": self.email, "account_id": workspace, "user_id": "fixture-member",
            "access_token": f"{name}-access", "refresh_token": "fixture-refresh",
        }
        credential_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": f"{name}.json", "email": self.email, "content": content,
        })
        return credential_id, content

    def _confirmed(self, credential_id, content, target):
        self.assertTrue(store.confirm_sync(
            credential_id=credential_id, backend=self.backend, generation=store.credential_generation(content),
            remote_account_id=target, count_upload=False,
        ))

    def _rotate(self, credential_id, content):
        rotated = {**content, "access_token": "rotated-access"}
        records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"content": rotated})
        return rotated

    def _set_job(self, credential_id, target, values):
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table()} SET {values} WHERE credential_id=%s AND target_key=%s",
                        (credential_id, target))

    def _job(self, target):
        return next(row for row in store.list_jobs(backend=self.backend) if row["target_key"] == target)

    def _handle(self, row):
        context = SimpleNamespace(
            run={"data": {"sync_job_id": row["id"], "generation": row["generation"]}},
            run_id=row["run_id"], execution_fence=None, lease=lambda **kwargs: nullcontext(),
            checkpoint=lambda: None, is_cancel_requested=lambda **kwargs: False,
        )
        with patch.object(jobs.client, "configured_backend_identity", return_value=self.backend):
            return jobs._handle(context)

    def test_legacy_success_does_not_backfill_same_row_with_a_different_workspace(self):
        credential_id, content = self._save("changed")
        self._confirmed(credential_id, content, 1560)
        self._set_job(credential_id, 1560, "credential_scope=NULL")
        records.patch_row(records.CODEX_CREDENTIALS, credential_id, {
            "content": {**content, "account_id": "fixture-free"}, "sub2api_account_id": None,
        })

        with patch.object(sub2api_schema, "_READY", set()):
            store.init()

        row = records.get_row(records.CODEX_CREDENTIALS, credential_id)
        self.assertIsNone(row.get("sub2api_account_id"))

    def test_scoped_success_backfills_after_same_identity_token_rotation(self):
        credential_id, content = self._save("unchanged")
        self._confirmed(credential_id, content, 1560)
        self._rotate(credential_id, content)
        records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"sub2api_account_id": None})

        with patch.object(sub2api_schema, "_READY", set()):
            store.init()

        row = records.get_row(records.CODEX_CREDENTIALS, credential_id)
        self.assertEqual(1560, row.get("sub2api_account_id"))
        self.assertEqual(self.backend, row.get("sub2api_backend_identity"))

    def _rename_at_rotation_check(self, credential_id, content, name):
        checked_reference = jobs._checked_reference

        def reuse_filename(job, **kwargs):
            reference = checked_reference(job, **kwargs)
            if reference["content"] != content:
                records.patch_row(records.CODEX_CREDENTIALS, credential_id, {"filename": f"{name}-moved.json"})
                self._save(name, "fixture-free")
            return reference

        return patch.object(jobs, "_checked_reference", side_effect=reuse_filename)

    def test_rotation_at_checkpoint_uses_stable_row_even_when_original_filename_is_reused(self):
        credential_id, content = self._save("checkpoint")
        self._confirmed(credential_id, content, 1560)
        self._set_job(credential_id, 1560, "status='queued',run_id=1")
        row = self._job(1560)
        rotated = self._rotate(credential_id, content)

        with self._rename_at_rotation_check(credential_id, content, "checkpoint"):
            result = self._handle(row)

        self.assertTrue(result.summary["superseded"])
        current = self._job(1560)
        self.assertEqual((credential_id, "checkpoint-moved.json", "pending"), (
            current["credential_id"], current["filename"], current["status"],
        ))
        self.assertEqual(store.credential_generation(rotated), current["generation"])

    def test_rotation_after_remote_failure_uses_stable_row_even_when_original_filename_is_reused(self):
        credential_id, content = self._save("failure")
        self._confirmed(credential_id, content, 1560)
        self._set_job(credential_id, 1560, "status='queued',run_id=1")
        row = self._job(1560)
        rotated = {**content, "access_token": "rotated-access"}

        def rotate_then_fail(*args, **kwargs):
            self._rotate(credential_id, content)
            raise jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟远端超时")

        with (
            self._rename_at_rotation_check(credential_id, content, "failure"),
            patch.object(jobs.client, "update_and_enable_configured_account", side_effect=rotate_then_fail),
        ):
            result = self._handle(row)

        self.assertTrue(result.summary["superseded"])
        current = self._job(1560)
        self.assertEqual((credential_id, "failure-moved.json", "pending"), (
            current["credential_id"], current["filename"], current["status"],
        ))
        self.assertEqual(store.credential_generation(rotated), current["generation"])

    def test_rotation_rechecks_workspace_inside_requeue_transaction(self):
        credential_id, content = self._save("late-workspace")
        self._confirmed(credential_id, content, 1560)
        self._set_job(credential_id, 1560, "status='queued',run_id=1")
        row = self._job(1560)
        self._rotate(credential_id, content)
        checked_reference = jobs._checked_reference

        def switch_workspace(job, **kwargs):
            reference = checked_reference(job, **kwargs)
            records.patch_row(records.CODEX_CREDENTIALS, credential_id, {
                "content": {**content, "account_id": "fixture-free"},
            })
            return reference

        with patch.object(jobs, "_checked_reference", side_effect=switch_workspace):
            self._handle(row)

        current = self._job(1560)
        self.assertEqual(credential_id, current["credential_id"])
        self.assertEqual(row["generation"], current["generation"])

    def test_first_generic_retry_requeues_after_rotation_without_associated_target(self):
        credential_id, content = self._save("generic")
        store.queue(
            "generic.json", backend=self.backend, generation=store.credential_generation(content),
            account_id=self.account_id, credential_id=credential_id, email=self.email,
        )
        self._set_job(credential_id, 0, "status='queued',run_id=1")
        row = self._job(0)
        rotated = self._rotate(credential_id, content)

        result = self._handle(row)

        self.assertTrue(result.summary["superseded"])
        current = self._job(0)
        self.assertEqual((credential_id, None, "pending"), (
            current["credential_id"], current["remote_account_id"], current["status"],
        ))
        self.assertEqual(store.credential_generation(rotated), current["generation"])

    def test_fenced_requeue_preserves_proven_scope_when_reusing_legacy_pending_job(self):
        credential_id, content = self._save("reused")
        generation = store.credential_generation(content)
        store.save_repair(self.backend, self.account_id, stage="sync_wait", remote_account_ids=[1560],
                          source_generation=generation)
        fields = dict(backend=self.backend, generation=generation, account_id=self.account_id,
                      credential_id=credential_id, email=self.email, remote_account_ids=[1560])
        initial, = store.queue("reused.json", **fields)
        scope = {"email": self.email, "account_id": "fixture-team", "user_id": "fixture-member"}

        reused, = store.queue("reused.json", trigger="automatic", expected_credential_scope=scope, **fields)
        self._rotate(credential_id, content)

        self.assertEqual(initial["id"], reused["id"])
        self.assertEqual(scope, reused["credential_scope"])
        self.assertEqual("fixture-team", jobs._checked_reference(reused)["content"]["account_id"])

    def test_passive_replacement_scope_survives_rotation_for_confirmed_and_pending_targets(self):
        for offset, confirmed in enumerate((True, False)):
            with self.subTest(confirmed=confirmed):
                old_target, new_target = (1560 + offset * 2, 1561 + offset * 2)
                credential_id, content = self._save(f"passive-{offset}", f"fixture-team-{offset}")
                self._confirmed(credential_id, content, old_target)
                self.assertTrue(reconcile_inactive_target(
                    credential_id, self.backend, old_target, new_target,
                    generation=store.credential_generation(content), credentials_confirmed=confirmed,
                ))
                self._rotate(credential_id, content)

                replacement = self._job(new_target)
                self.assertEqual("success" if confirmed else "pending", replacement["status"])
                self.assertEqual({
                    "email": self.email, "account_id": f"fixture-team-{offset}", "user_id": "fixture-member",
                }, replacement["credential_scope"])
                self.assertEqual(f"fixture-team-{offset}", jobs._checked_reference(replacement)["content"]["account_id"])
