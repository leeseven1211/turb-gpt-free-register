"""注册来源的重复、迟到和并发投影只写入新的事实。"""
from datetime import datetime, timezone

from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import attempt_noop as facts


STAMP = datetime(2026, 12, 10, 8, 30, tzinfo=timezone.utc)
JOB = {"status": "failed", "updated_at": STAMP}
SAVED = {"id": 10, "email": "attempt@example.test", "access_token": "synthetic",
         "extra_json": {"registration_checkpoint": "registered"}}


class AttemptProjectionTests(OperationStoreFixture):
    def test_replaying_a_locked_attempt_needs_no_more_queries(self):
        job = {**JOB, "status": "success", "completed_at": STAMP}
        created, queries = facts.project(job, SAVED)
        self.assertEqual(["INSERT"], queries)
        before = facts.snapshot()
        self.assertEqual("core_persisted", created["checkpoint"])
        self.assertEqual("registered", before["data"]["checkpoint_migration"]["from"])
        self.assertEqual(STAMP, before["completed_at"])
        after, queries = facts.project(job, SAVED)
        self.assertEqual([], queries)
        self.assertEqual(created, after)
        self.assertEqual(before, facts.snapshot())

    def test_unrelated_uuid_collision_is_not_a_root_conflict(self):
        self.assertTrue(facts.conflicting_uuid_rejected())
        self.assertIsNone(facts.snapshot())

    def test_only_a_source_timestamp_change_is_still_projected(self):
        facts.project(JOB)
        changed = {**JOB, "updated_at": STAMP.replace(minute=31)}
        row, queries = facts.project(changed)
        self.assertEqual(["UPDATE"], queries)
        self.assertEqual(changed["updated_at"], row["updated_at"])
        self.assertEqual([], facts.project(changed)[1])

    def test_unknown_source_time_only_advances_on_new_facts(self):
        facts.project({})
        before = facts.snapshot()
        self.assertEqual([], facts.project({})[1])
        self.assertEqual(before, facts.snapshot())
        row, queries = facts.project({"email": "changed@example.test"})
        self.assertEqual(["UPDATE"], queries)
        self.assertEqual("changed@example.test", row["email_snapshot"])
        after = facts.snapshot()
        self.assertNotEqual(before["version"], after["version"])
        self.assertEqual([], facts.project({})[1])
        self.assertEqual(after, facts.snapshot())

    def test_replay_cannot_undo_an_uncertain_result_or_lose_registration_data(self):
        facts.project(JOB)
        facts.set_uncertain()
        before = facts.snapshot()
        self.assertEqual([], facts.project(JOB)[1])
        self.assertEqual(before, facts.snapshot())
        row, queries = facts.project(JOB, SAVED)
        self.assertEqual(["UPDATE"], queries)
        self.assertEqual("request_unknown", row["target_status"])
        self.assertTrue(row["data"]["other"])
        success = {**JOB, "status": "partial_success", "completed_at": STAMP}
        with self.assertRaisesRegex(RuntimeError, "模拟调用方回滚"):
            facts.project(success, SAVED, abort=True)
        self.assertEqual("request_unknown", facts.snapshot()["target_status"])
        changed, queries = facts.project(success, SAVED)
        self.assertEqual(["UPDATE"], queries)
        self.assertEqual("account_available", changed["target_status"])
        self.assertEqual(STAMP, changed["completed_at"])

    def test_concurrent_first_projection_and_late_callback_preserve_deactivation(self):
        ids = facts.concurrent_create(JOB, [None, {**SAVED, "deactivated": True}])
        self.assertEqual(ids[0], ids[1])
        self.assertIsInstance(ids[0], int)
        self.assertEqual("deactivated", facts.snapshot()["target_status"])
        row, _ = facts.project(JOB, SAVED)
        self.assertEqual("failed", row["checkpoint"])
        self.assertEqual("confirmed", row["remote_identity_state"])
        self.assertEqual("confirmed", row["remote_account_state"])
        self.assertEqual("deactivated", row["target_status"])
        before = facts.snapshot()
        self.assertEqual([], facts.project(JOB, SAVED)[1])
        self.assertEqual(before, facts.snapshot())
