"""取消集合的语句分块上限与调用方事务原子性。"""
from __future__ import annotations

import uuid
from unittest.mock import patch


from core.storage.operations import legacy_task_store, schema
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_account_facts as account_fixture
from tests.storage_support import operations_cancellation_seed as cancel_seed
from tests.storage_support import operations_cancellation_work as fixture


class CancellationChunkBoundsTests(PostgresTestCase):
    def setUp(self):
        account_fixture.initialize_records()
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        schema.init_operation_schema()

    def runs(self, count, *, accounts=(), targets=(), batch_id=None):
        return cancel_seed.create_cancel_runs(count, accounts=accounts, targets=targets, batch_id=batch_id)

    def managed_runs(self, count):
        return cancel_seed.create_managed_cancel_runs(count)

    @staticmethod
    def requests(runs):
        return [{"id": row["run_id"], "expected_status": "queued", "reason": "chunk test"} for row in runs]

    def test_501_cancellations_never_send_more_than_500_json_rows(self):
        runs = self.runs(501)
        with fixture.cancellation_scope() as work, fixture.observe_cancel_writes() as observed:
            replies = work.cancel(self.requests(runs))
        sizes = observed["all"]
        self.assertEqual(len(replies), 501)
        self.assertEqual({row["status"] for row in replies.values()}, {"cancelled"})
        self.assertEqual(sorted(sizes), [1, 500])


    def test_managed_501_bounds_all_writes_after_global_prelocks_and_preserves_release_cas(self):
        runs, accounts, targets = self.managed_runs(501)
        fixture.supersede_account_queue_markers(accounts)
        with fixture.cancellation_scope() as work, fixture.observe_cancel_writes() as observed:
            replies = work.cancel(self.requests(runs)[::-1])
        sizes = {key: observed[key] for key in ("cancel", "release", "managed")}
        prelocks = observed["prelocks"]
        self.assertEqual(sizes, {"cancel": [500, 1], "release": [500, 1], "managed": [500, 1]})
        self.assertEqual(len(prelocks), 4)
        self.assertTrue(prelocks[0]["target_lock"])
        for position, table in enumerate(("registered_accounts", "operation_tasks", "operation_runs"), 1):
            self.assertEqual(table, prelocks[position]["relation"])
        self.assertEqual([row["size"] for row in prelocks], [501, 501, 501, 501])
        self.assertTrue(all(row["status"] == "cancelled" for row in replies.values()))
        statuses, revisions, outbox = fixture.managed_cancel_projection(accounts, targets)
        self.assertEqual([row["live_check_status"] for row in statuses[:2]], ["queued", "queued"])
        self.assertEqual({row["live_check_status"] for row in statuses[2:]}, {"cancelled"})
        self.assertEqual(revisions, {(1, "closed")})
        self.assertEqual(outbox, sorted(targets))

    def test_second_chunk_failure_rolls_back_entire_wave_but_keeps_caller_note(self):
        for stage in ("cancel", "release", "managed"):
            with self.subTest(stage=stage):
                runs, accounts, targets = self.managed_runs(501)
                note_id = record_fixtures.create_account({"email": f"note-{uuid.uuid4().hex}@example.test"})
                with fixture.cancellation_scope() as work:
                    before = work.snapshot(runs, accounts, targets)
                    work.write_caller_note(note_id)
                    with fixture.observe_cancel_writes(fail_stage=stage) as observed:
                        with self.assertRaisesRegex(RuntimeError, "second chunk failed"):
                            work.cancel( self.requests(runs))
                    self.assertEqual(observed["writes"], 2)
                    self.assertEqual(work.snapshot(runs, accounts, targets), before)
                    self.assertEqual(work.caller_note(note_id), "keep me")
                with fixture.cancellation_scope() as work:
                    self.assertEqual(work.snapshot(runs, accounts, targets), before)
                    self.assertEqual(work.caller_note(note_id), "keep me")

    def test_managed_targets_publish_once_even_when_all_run_cas_checks_are_skipped(self):
        runs, _, targets = self.managed_runs(501)
        requests = self.requests(runs)
        for item in requests:
            item["expected_status"] = "running"
        with fixture.cancellation_scope() as work:
            replies = work.cancel( requests)
        self.assertTrue(all(row.get("cancel_skipped") and row["status"] == "queued" for row in replies.values()))
        _, revisions, outbox = fixture.managed_cancel_projection([], targets)
        self.assertEqual(revisions, {(1, "not_started")})
        self.assertEqual(outbox, sorted(targets))
        self.assertEqual(fixture.cancel_event_count(runs), 0)

    def test_idle_connection_retains_caller_rollback_authority_over_all_chunks(self):
        runs = self.runs(501)
        with fixture.cancellation_scope() as work:
            work.cancel( self.requests(runs))
            work.discard_cancellation()
        self.assertEqual(fixture.run_cancel_states(runs), {("queued", None)})

    def test_same_task_across_chunks_uses_largest_changed_run_for_task_projection(self):
        runs = self.runs(501)
        shared_task = runs[0]["task_id"]
        fixture.share_last_running_task(runs, shared_task)
        requests = self.requests(runs)
        requests[-1]["expected_status"] = "running"
        with fixture.cancellation_scope() as work:
            replies = work.cancel( requests[::-1])
        self.assertEqual(replies[runs[0]["run_id"]]["status"], "cancelled")
        self.assertEqual(replies[runs[-1]["run_id"]]["status"], "cancelling")
        self.assertEqual(fixture.task_cancel_state(shared_task), {
            "status": "cancelling", "current_stage": "cancelling", "completed_at": None})
