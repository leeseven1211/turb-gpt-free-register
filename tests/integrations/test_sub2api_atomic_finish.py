"""Sub2API 终态写入必须和凭证投影保持同一事务。"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

from core.storage import codex
from core.storage.operations import store as operation
from tests.integrations.sub2api_job_fixture import Sub2ApiJobFixture
from tests.storage_support import integration_record_reads
from tests.support_pg import PostgresTestCase


class Sub2ApiAtomicFinishTests(Sub2ApiJobFixture, PostgresTestCase):
    def _running_job(self, remote_account_id=41):
        self.jobs.queue_sync(self.filename, remote_account_ids=[remote_account_id])
        queued = self.rows()[0]
        running = self.store.begin(
            queued["id"], generation=queued["generation"], run_id=queued["run_id"]
        )
        self.assertIsNotNone(running)
        return running

    def test_finish_rolls_back_credential_projection_when_outer_write_fails(self):
        row = self._running_job()

        def fail_after_metadata_write():
            raise RuntimeError("外层终态写入失败")

        with self.assertRaisesRegex(RuntimeError, "外层终态写入失败"):
            self.store.finish(
                row["id"], generation=row["generation"], run_id=row["run_id"],
                status="success", stage="complete", remote_account_id=41,
                metadata={"kind": "uploaded", "filename": self.filename},
                write_metadata=fail_after_metadata_write,
            )

        self.assertEqual("running", self.rows()[0]["status"])
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))

    def test_same_success_receipt_counts_once_and_new_manual_round_counts_again(self):
        row = self._running_job()
        arguments = dict(
            job_id=row["id"], generation=row["generation"], run_id=row["run_id"],
            status="success", stage="complete", remote_account_id=41,
            metadata={"kind": "uploaded", "filename": self.filename},
        )
        self.assertTrue(self.store.finish(**arguments))
        self.assertTrue(self.store.finish(**arguments))
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual(1, int(credential.get("sub2_uploaded_count") or 0))

        operation.finish_run(row["run_id"], status="success")
        self.jobs.queue_sync(self.filename, remote_account_ids=[41], preferred_job_id=row["id"])
        next_row = self.rows()[0]
        self.assertNotEqual(row["run_id"], next_row["run_id"])
        running = self.store.begin(
            next_row["id"], generation=next_row["generation"], run_id=next_row["run_id"]
        )
        self.assertIsNotNone(running)
        self.assertFalse(self.store.finish(**arguments))
        self.assertTrue(self.store.finish(
            job_id=next_row["id"], generation=next_row["generation"], run_id=next_row["run_id"],
            status="success", stage="complete", remote_account_id=41,
            metadata={"kind": "uploaded", "filename": self.filename},
        ))
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual(2, int(credential.get("sub2_uploaded_count") or 0))

    def test_failed_metadata_rolls_back_when_outer_write_fails(self):
        row = self._running_job()
        codex.mark_codex_sub2_sync_error(self.filename, "先前错误")

        def abort():
            raise RuntimeError("失败回执未完成")

        with self.assertRaisesRegex(RuntimeError, "失败回执未完成"):
            self.store.finish(
                row["id"], generation=row["generation"], run_id=row["run_id"],
                status="pending", stage="upload", remote_account_id=41,
                metadata={"kind": "failed", "filename": self.filename, "error": "本次错误"},
                write_metadata=abort,
            )
        self.assertEqual("running", self.rows()[0]["status"])
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual("先前错误", credential["sub2_sync_error"])

    def test_concurrent_successes_do_not_count_twice_or_allow_another_target(self):
        row = self._running_job()

        def submit(remote_id):
            return self.store.finish(
                row["id"], generation=row["generation"], run_id=row["run_id"],
                status="success", stage="complete", remote_account_id=remote_id,
                metadata={"kind": "uploaded", "filename": self.filename},
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual([True, True], list(pool.map(submit, [41, 41])))
        self.assertFalse(submit(42))
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual((1, 41), (credential["sub2_uploaded_count"], credential["sub2api_account_id"]))
        self.assertEqual(41, self.rows()[0]["remote_account_id"])

    def test_finish_rejects_old_generation_after_credential_rotation(self):
        row = self._running_job()
        rotated = {**self.credential, "access_token": "fixture-at-rotated"}
        codex.save_codex_credential_record(self.filename, rotated)

        self.assertFalse(self.store.finish(
            row["id"], generation=row["generation"], run_id=row["run_id"],
            status="success", stage="complete", remote_account_id=41,
            metadata={"kind": "uploaded", "filename": self.filename},
        ))
        self.assertEqual("running", self.rows()[0]["status"])
        credential = integration_record_reads.find_codex_credential_by_filename(self.filename)
        self.assertEqual(0, int(credential.get("sub2_uploaded_count") or 0))
