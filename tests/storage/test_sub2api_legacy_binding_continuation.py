"""旧补传行在已验证目标归属下接续同身份的新 Token。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from core.integrations.sub2api import automatic_sync, jobs
from core.storage import sub2api as store
from tests.storage_support import record_fixtures, sub2api_bindings
from tests.support_pg import PostgresTestCase


class Sub2ApiLegacyBindingContinuationTests(PostgresTestCase):
    backend = "legacy-binding-fixture"
    email = "legacy-binding@example.test"
    target = 1560

    def setUp(self):
        self.account_id = record_fixtures.create_account({"email": self.email})
        self.enterContext(patch.object(jobs, "enqueue_due"))
        for name in ("update_and_enable_configured_account", "upload_and_enable_configured_codex_oauth_credential"):
            self.enterContext(patch.object(jobs.client, name, side_effect=AssertionError("测试不应调用远端")))

    def _seed(self, *, legacy=True, snapshot=True):
        self.content = {
            "email": self.email, "account_id": "fixture-team", "user_id": "fixture-member",
            "access_token": "fixture-old-access", "refresh_token": "fixture-refresh",
        }
        self.credential_id = record_fixtures.create_codex_credential({
            "filename": "legacy.json", "email": self.email, "content": self.content,
        })
        generation = store.credential_generation(self.content)
        self.assertTrue(store.confirm_sync(
            credential_id=self.credential_id, backend=self.backend, generation=generation,
            remote_account_id=self.target, count_upload=False,
        ))
        if legacy:
            sub2api_bindings.clear_credential_scope(self.credential_id, self.target)
        self.original = self._job()
        if snapshot:
            store.save_repair(self.backend, self.account_id, stage="reauth_wait",
                remote_account_ids=[self.target], source_generation=generation,
                source_credential={**self._scope(), "credential_id": self.credential_id,
                                   "generation": generation, "targets": [self.target]})

    def _scope(self):
        return {"email": self.content["email"], "account_id": self.content["account_id"],
                "user_id": self.content["user_id"]}

    def _rotate(self, **changes):
        self.content = {**self.content, "access_token": "fixture-new-access", **changes}
        record_fixtures.update_codex_credential(self.credential_id, {"content": self.content})

    def _job(self):
        return next(row for row in store.list_jobs(backend=self.backend) if row["target_key"] == self.target)

    def _queue(self, entry):
        if entry == "collection":
            sub2api_bindings.queue_monitor_intent(self.backend, {
                "account_id": self.account_id, "email": self.email, "filename": "legacy.json",
                "credential_id": self.credential_id, "generation": store.credential_generation(self.content),
                "remote_account_ids": [self.target], "credential_scope": self._scope(),
            })
            return
        return automatic_sync.queue_associated_targets(
            "legacy.json", self.credential_id, self.backend,
            remote_account_ids=[self.target], trigger=entry,
        )

    def _assert_continued(self):
        row = self._job()
        self.assertEqual(self.original["id"], row["id"])
        self.assertEqual("pending", row["status"])
        self.assertEqual(store.credential_generation(self.content), row["generation"])
        self.assertEqual(self._scope(), row["credential_scope"])
        self.assertIsNone(row["task_id"])
        self.assertIsNone(row["run_id"])
        self.assertEqual(1, len(store.list_jobs(backend=self.backend)))

    def test_automatic_sync_continues_legacy_success_after_token_rotation(self):
        self._seed()
        self._rotate()
        self.assertEqual("pending", self._queue("automatic")["status"])
        self._assert_continued()

    def test_monitor_oauth_continues_legacy_success_after_token_rotation(self):
        self._seed()
        self._rotate()
        self.assertEqual("pending", self._queue("sub2api_monitor")["status"])
        self._assert_continued()

    def test_collection_continues_legacy_success_after_token_rotation(self):
        self._seed()
        self._rotate()
        self._queue("collection")
        self._assert_continued()

    def test_parallel_continuation_reuses_one_job_and_preserves_current_binding(self):
        self._seed()
        self._rotate()
        barrier = Barrier(2)

        def enqueue():
            barrier.wait(timeout=10)
            return jobs.queue_sync(
                "legacy.json", remote_account_ids=[self.target], trigger="sub2api_monitor",
                expected_backend=self.backend, expected_credential_id=self.credential_id,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: enqueue(), range(2)))

        self.assertEqual([[self.original["id"]]] * 2,
                         [[row["id"] for row in result["items"]] for result in results])
        self._assert_continued()

    def test_monitor_rejects_legacy_success_without_ownership_proof(self):
        self._seed(snapshot=False)
        self._rotate()
        result = self._queue("sub2api_monitor")
        self.assertEqual("sub2api_credential_identity_mismatch", result["reason_code"])
        self.assertEqual(self.original, self._job())

    def test_monitor_rejects_same_row_after_workspace_changes(self):
        self._seed()
        self._rotate(account_id="fixture-other-team")
        result = self._queue("sub2api_monitor")
        self.assertEqual("sub2api_credential_identity_mismatch", result["reason_code"])
        self.assertEqual(self.original, self._job())

    def test_monitor_rejects_same_row_after_user_changes(self):
        self._seed()
        self._rotate(user_id="fixture-other-member")
        result = self._queue("sub2api_monitor")
        self.assertEqual("sub2api_credential_identity_mismatch", result["reason_code"])
        self.assertEqual(self.original, self._job())

    def test_collection_preserves_explicit_scope_conflict(self):
        self._seed(legacy=False)
        self._rotate(user_id="fixture-other-member")
        self._queue("collection")
        self.assertEqual(self.original, self._job())

    def test_collection_does_not_resume_legacy_row_without_complete_identity(self):
        self._seed()
        self._rotate(user_id="")
        self._queue("collection")
        self.assertEqual(self.original, self._job())

    def test_collection_does_not_take_over_another_credential_with_the_same_filename(self):
        self._seed()
        record_fixtures.update_codex_credential(self.credential_id, {"filename": "original-moved.json"})
        self.credential_id = record_fixtures.create_codex_credential({
            "filename": "legacy.json", "email": self.email, "content": self.content,
        })
        self._rotate()
        self._queue("collection")
        self.assertEqual(self.original, self._job())

    def test_monitor_preserves_disconnection_after_token_rotation(self):
        self._seed()
        self.assertTrue(store.disconnect_target(
            self.credential_id, self.backend, self.target,
            generation=store.credential_generation(self.content),
        ))
        before = self._job()
        self._rotate()
        self.assertEqual("sub2api_remote_deleted", self._queue("sub2api_monitor")["reason_code"])
        self.assertEqual(before, self._job())
