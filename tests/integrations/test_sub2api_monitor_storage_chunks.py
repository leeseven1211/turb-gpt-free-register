"""Sub2API 巡检集合写入的 501 条边界与调用方整波回滚。"""
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records, sub2api_chunk_transactions
from tests.storage_support.sub2api_chunk_data import ChunkData


class Sub2ApiMonitorStorageChunkTests(PostgresTestCase):
    def setUp(self):
        self.data = ChunkData()
        self.backend = self.data.backend
        self.credential_id = self.data.credential_id
        self.owner = self.data.owner

    def repair_states(self):
        return self.data.repair_states()

    def rows(self, kind):
        return self.data.rows(kind)

    def seed_jobs(self):
        return self.data.seed_jobs()

    def execute_bounded(self, kind, payload=None):
        sizes, same_connections = sub2api_chunk_transactions.execute_bounded(self.data, kind, payload)
        for same, size in zip(same_connections, sizes):
            self.assertIs(same, True, "分块必须共享调用方连接")
            self.assertLessEqual(size, 500, "批量语句JSON载荷超过500条")
        self.assertEqual(sum(sizes), 501)
        self.assertGreaterEqual(len(sizes), 2)

    def assert_second_chunk_rollback(self, kind, action, payload=None):
        before = self.rows(kind)
        writes = []
        with self.assertRaisesRegex(RuntimeError, "second chunk failed"):
            sub2api_chunk_transactions.fail_second_chunk(self.data, action, writes, payload)
        self.assertEqual(len(writes), 2)
        self.assertEqual(self.rows(kind), before, "后块失败不得留下前块写入")
        self.assertNotIn("wave_note", other_records.snapshot_account(self.owner))

    def test_501_repair_updates_have_bounded_payloads_and_keep_replacement_mapping(self):
        states = self.repair_states()
        self.execute_bounded("repairs", states)
        rows = self.rows("repairs")
        self.assertEqual(len(rows), 501)
        for row in rows:
            account_id = row["account_id"]
            self.assertEqual(row["data"]["stage"], "waiting_manual")
            self.assertTrue(row["data"]["manual_requested"])
            self.assertEqual(row["data"]["remote_account_ids"], [400000 + account_id, 300000 + account_id])
            self.assertEqual(row["data"]["superseded_targets"], {
                str(100000 + account_id): 400000 + account_id,
                str(200000 + account_id): 400000 + account_id,
            })

    def test_501_new_sync_targets_have_bounded_payloads_and_keep_frozen_identity(self):
        self.execute_bounded("new_jobs")
        rows = self.rows("jobs")
        self.assertEqual([row["remote_account_id"] for row in rows], list(range(5000, 5501)))
        self.assertEqual({(row["credential_id"], row["account_id"], row["generation"], row["status"])
                          for row in rows}, {(self.credential_id, self.owner, "new-generation", "pending")})

    def test_501_job_patches_have_bounded_payloads_and_keep_all_updates(self):
        self.seed_jobs()
        self.execute_bounded("job_patches")
        rows = self.rows("jobs")
        self.assertEqual(len(rows), 501)
        self.assertEqual({(row["generation"], row["status"], row["stage"], row["error_code"])
                          for row in rows}, {("new-generation", "pending", "collection-updated", None)})
        self.assertTrue(all(row["dispatch_requested"] for row in rows))

    def test_second_repair_chunk_failure_rolls_back_every_repair_and_caller_write(self):
        states = self.repair_states()
        self.assert_second_chunk_rollback(
            "repairs", "repairs", states)

    def test_second_new_target_chunk_failure_rolls_back_every_new_job_and_caller_write(self):
        self.assert_second_chunk_rollback(
            "jobs", "new_jobs")

    def test_second_job_patch_chunk_failure_rolls_back_every_job_and_caller_write(self):
        self.seed_jobs()
        self.assert_second_chunk_rollback("jobs", "job_patches")
