"""流式归档的races回归。"""
from tests.storage_support import internal_storage_hooks as storage_hooks
import gzip
import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from core.operations import retention
from core.runtime import scheduler_state
from core.storage.operations import history, store
from tests.storage_support import operations_stream_mutations as fixture


class RetentionRacesCases:
    def test_filesystem_timeout_is_reported_and_does_not_delete_rows(self):
        self._seed_task()
        def timeout(_):
            raise TimeoutError("archive volume timeout")
        with self.assertRaisesRegex(TimeoutError, "archive volume timeout"):
            store.cleanup_terminal_history(retention_days=7, archive=timeout)
        self.assertEqual((1, 5), self._retained_rows())


    def test_task_reassigned_after_candidate_selection_is_read_again_next_time(self):
        task_id = self._seed_task()
        batch_id = self._seed_batch()
        fixture.mark_history_batch_running(batch_id)

        def attach_to_batch(task_ids):
            fixture.attach_batch_reference("task", batch_id, task_id, None)

        snapshots = []
        with storage_hooks.observe_event_piece(before=attach_to_batch):
            first = store.cleanup_terminal_history(retention_days=7, archive=snapshots.append)
        self.assertTrue(first.get("retry"))
        self.assertEqual([], snapshots)
        self.assertEqual((1, 5), self._retained_rows())
        second = store.cleanup_terminal_history(retention_days=7, archive=snapshots.append)
        self.assertEqual(1, second["deleted_tasks"])
        self.assertEqual([batch_id], [row["id"] for row in snapshots[0]["batches"]])


    def test_single_oversize_event_is_archived_alone_between_smaller_pieces(self):
        self._seed_task()
        ids = fixture.history_event_ids()
        fixture.grow_event_message(ids[2])
        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(history, "_PAGE_BYTES", 2048):
            pieces = []
            for _ in range(3):
                result = retention._cleanup_batch(7, lambda: None)
                with gzip.open(result["archive"]["path"], "rt") as handle:
                    pieces.append(json.load(handle))
        self.assertEqual([ids[:2], ids[2:3], ids[3:]], [[row["id"] for row in piece["events"]] for piece in pieces])
        self.assertEqual(8192, len(pieces[1]["events"][0]["message"]))
        self.assertEqual([0, 0, 1], [len(piece["tasks"]) for piece in pieces])
        self.assertEqual((0, 0), self._retained_rows())


    def test_event_growing_between_budget_and_read_invalidates_piece(self):
        self._seed_task()
        event_id = fixture.first_history_event_id()

        def grow_before_read(metadata, sections, **kwargs):
            fixture.grow_event_message(event_id)
            return write_file(metadata, sections, **kwargs)

        write_file = retention.archive_snapshot_stream
        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(history, "_PAGE_BYTES", 2048), patch.object(retention, "archive_snapshot_stream", side_effect=grow_before_read):
            result = retention._cleanup_batch(7, lambda: None)
            self.assertTrue(result.get("retry"))
            self.assertEqual([], list(Path(directory).iterdir()))
        self.assertEqual((1, 5), self._retained_rows())


    def test_execution_permit_created_during_archive_protects_task_until_release(self):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)

        def claim(_):
            fixture.claim_archive_run(run_id)

        result = store.cleanup_terminal_history(retention_days=7, archive=claim)
        self.assertTrue(result.get("retry"))
        self.assertEqual((1, 5), self._retained_rows())
        self.assertEqual(0, store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)["deleted_tasks"])
        fixture.release_archive_run(run_id)
        self.assertEqual(1, store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)["deleted_tasks"])


    def test_two_cleaners_commit_only_one_archive(self):
        self._seed_task()
        barrier = threading.Barrier(2)
        first_file = threading.Event()
        writer = retention.archive_snapshot_stream

        def publish(*args, **kwargs):
            result = writer(*args, **kwargs)
            first_file.set()
            barrier.wait(timeout=8)
            return result

        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(retention, "archive_snapshot_stream", side_effect=publish), \
                ThreadPoolExecutor(max_workers=2) as workers:
            first = workers.submit(retention._cleanup_batch, 7, lambda: None)
            self.assertTrue(first_file.wait(timeout=8))
            results = [first, workers.submit(retention._cleanup_batch, 7, lambda: None)]
            self.assertEqual([0, 1], sorted(f.result(timeout=12)["deleted_tasks"] for f in results))
            self.assertEqual(1, len(list(Path(directory).glob("*.json.gz"))))
            self.assertEqual((0, 0), self._retained_rows())


    def test_inconsistent_event_keeps_its_two_owners_without_blocking_unrelated_task(self):
        first, second, normal = self._seed_tasks(3)
        run_id = self._seed_run(first)
        fixture.cross_link_event(second, run_id)
        archives = []
        result = store.cleanup_terminal_history(retention_days=7, archive=archives.append)
        self.assertEqual(1, result["deleted_tasks"])
        self.assertEqual([normal], [r["id"] for r in archives[0]["tasks"]])
        self.assertEqual((2, 1), self._retained_rows())

    def test_event_of_non_candidate_keeps_its_run_owner(self):
        owner, active, normal = self._seed_tasks(3)
        fixture.mark_history_task_running(active)
        fixture.cross_link_event(active, self._seed_run(owner))
        archives = []
        result = store.cleanup_terminal_history(retention_days=7, archive=archives.append)
        self.assertEqual(1, result["inconsistent_tasks"])
        self.assertEqual([normal], [r["id"] for r in archives[0]["tasks"]])
        self.assertEqual((2, 1), self._retained_rows())

    def test_batch_items_protect_both_directions_across_candidate_boundary(self):
        first, second, active, normal = self._seed_tasks(4)
        fixture.mark_history_task_running(active)
        batch_id = self._seed_batch()
        fixture.cross_link_batch_item(batch_id, active, self._seed_run(first))
        fixture.cross_link_batch_item(batch_id, second, self._seed_run(active, number=2))
        archives = []
        result = store.cleanup_terminal_history(retention_days=7, archive=archives.append)
        self.assertEqual(2, result["inconsistent_tasks"])
        self.assertEqual([normal], [r["id"] for r in archives[0]["tasks"]])
        self.assertEqual((3, 0), self._retained_rows())
        self.assertEqual(1, fixture.remaining_batch_count())

    def test_event_appended_during_archive_rolls_back_deletion_of_original_events(self):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)
        result = store.cleanup_terminal_history(
            retention_days=7, archive=lambda _: fixture.cross_link_event(task_id, run_id),
        )
        self.assertTrue(result["retry"])
        self.assertEqual((1, 6), self._retained_rows())

    def test_pending_projection_preserves_task_and_old_batch_until_consumed(self):
        task_id = self._seed_task()
        batch_id = self._seed_batch()
        fixture.add_projection_request(task_id, batch_id)
        result = store.cleanup_terminal_history(retention_days=7, archive=self.fail)
        self.assertEqual((0, 0), (result["deleted_tasks"], result["deleted_batches"]))
        self.assertEqual((1, 5), self._retained_rows())
        self.assertEqual(1, fixture.remaining_batch_count())
        fixture.consume_projection_request(task_id)
        result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertEqual((1, 1), (result["deleted_tasks"], result["deleted_batches"]))

    def test_request_created_during_event_only_archive_prevents_partial_cleanup(self):
        task_id = self._seed_task()
        batch_id = self._seed_batch()
        with patch.object(history, "_EVENT_ROWS", 2):
            result = store.cleanup_terminal_history(
                retention_days=7, archive=lambda _: fixture.add_projection_request(task_id, batch_id),
            )
        self.assertTrue(result["retry"])
        self.assertEqual((1, 5), self._retained_rows())

    def test_request_created_during_archive_prevents_empty_batch_cleanup(self):
        task_id = self._seed_task()
        fixture.mark_history_task_running(task_id)
        batch_id = self._seed_batch()
        result = store.cleanup_terminal_history(
            retention_days=7, archive=lambda _: fixture.add_projection_request(task_id, batch_id),
        )
        self.assertTrue(result["retry"])
        self.assertEqual(1, fixture.remaining_batch_count())

    def test_non_fk_writes_are_blocked_only_after_event_recheck(self):
        self._seed_run(self._seed_task())
        with fixture.observe_archive_writers() as allowed:
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertEqual(1, result["deleted_tasks"])
        self.assertEqual({"events": (True, True), "delete": (False, False)}, allowed)

    def test_archive_without_dependencies_never_upgrades_shared_table_lock(self):
        self._seed_task()
        with fixture.hold_archive_dependency_reader():
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertEqual(1, result["deleted_tasks"])

    def test_deleting_dependencies_requires_write_lock_before_first_delete(self):
        self._seed_task()
        fixture.add_completed_archive_dependency()
        with fixture.hold_archive_dependency_reader(), fixture.observe_archive_writers() as observed:
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertTrue(result["retry"])
        self.assertNotIn("delete", observed)
        self.assertEqual((1, 5), self._retained_rows())
        self.assertEqual(1, fixture.remaining_dependency_count())
        result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertEqual(1, result["deleted_tasks"])
        self.assertEqual(0, fixture.remaining_dependency_count())

    def test_event_only_archive_never_upgrades_shared_lock_even_with_dependencies(self):
        self._seed_task()
        fixture.add_completed_archive_dependency()
        with fixture.hold_archive_dependency_reader(), patch.object(history, "_EVENT_ROWS", 2):
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertEqual(2, result["deleted_events"])
        self.assertEqual((1, 3), self._retained_rows())
        self.assertEqual(1, fixture.remaining_dependency_count())

    def test_busy_permit_writer_retries_without_deleting_any_events(self):
        self._seed_run(self._seed_task())
        with fixture.hold_archive_permit_writes():
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertTrue(result["retry"])
        self.assertEqual((1, 5), self._retained_rows())
        self.assertEqual(1, store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)["deleted_tasks"])


    def test_busy_run_releases_task_and_future_cycle_completes(self):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)
        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)):
            with fixture.hold_archive_run(run_id) as busy_run:
                with self.assertRaises(scheduler_state.PeriodicCycleRetry):
                    retention.cleanup_once()
                busy_run.verify_task_unlocked(task_id)
                self.assertEqual((1, 5), self._retained_rows())
                self.assertEqual([], list(Path(directory).iterdir()))
            result = retention.cleanup_once()
            self.assertEqual(1, result["deleted_tasks"])
            self.assertEqual(5, result["deleted_events"])
            with gzip.open(result["last_archive"]["path"], "rt") as archive:
                self.assertEqual([run_id], [row["id"] for row in json.load(archive)["runs"]])


    def test_same_event_id_updated_during_archive_survives(self):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)
        def change(snapshot):
            fixture.change_archived_event(task_id, run_id, snapshot["events"][0]["id"])
            return {"verified": True}
        result = store.cleanup_terminal_history(retention_days=7, archive=change)
        self.assertTrue(result["retry"])
        self.assertNotIn("archive", result)
        self.assertEqual((1, 5), self._retained_rows())
        committed = []
        self.assertEqual(1, store.cleanup_terminal_history(retention_days=7, archive=committed.append)["deleted_tasks"])
        self.assertEqual("new", committed[0]["events"][0]["message"])


    def test_added_run_and_unfinished_dependency_during_archive_keep_task(self):
        task_id = self._seed_task()
        result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: self._seed_run(task_id))
        self.assertTrue(result["retry"])
        def add_dependency(_):
            fixture.add_unfinished_archive_dependency()
        result = store.cleanup_terminal_history(retention_days=7, archive=add_dependency)
        self.assertTrue(result["retry"])
        self.assertEqual((1, 5), self._retained_rows())


    def test_large_event_history_commits_bounded_pieces_without_gaps(self):
        task_id = self._seed_task()
        fixture.extend_history_events(task_id)
        pieces = []
        def archive(snapshot):
            pieces.append([r['id'] for r in snapshot['events']])
            return {"verified": True}
        first = store.cleanup_terminal_history(retention_days=7, archive=archive)
        self.assertEqual(0, first['deleted_tasks'])
        self.assertTrue(first['has_more'])
        self.assertGreater(first['deleted_events'], 0)
        self.assertEqual((1, 2505-first['deleted_events']), self._retained_rows())
        self.assertFalse(first.get('native_log_files'))
        for _ in range(10):
            if store.cleanup_terminal_history(retention_days=7, archive=archive)['deleted_tasks']:
                break
        self.assertEqual((0, 0), self._retained_rows())
        self.assertEqual(list(range(1,2506)), [i for piece in pieces for i in piece])
