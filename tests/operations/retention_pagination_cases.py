"""流式归档的pagination回归。"""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from core.operations import retention
from core.runtime import scheduler_state
from core.storage.operations import history, store
from tests.storage_support import operations_stream_mutations as fixture


class RetentionPaginationCases:
    def test_busy_pages_do_not_starve_other_history_across_scheduler_cycles(self):
        ids = self._seed_tasks(5)
        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(history, "_CANDIDATES", 2), patch.object(retention, "_MAX_BATCHES_PER_RUN", 2):
            with fixture.hold_terminal_tasks(ids[:4]):
                with self.assertRaises(scheduler_state.PeriodicCycleRetry):
                    retention.cleanup_once()
                with self.assertRaises(scheduler_state.PeriodicCycleRetry):
                    retention.cleanup_once()
                self.assertEqual((4, 0), self._retained_rows())
            for _ in range(4):
                try:
                    retention.cleanup_once()
                    break
                except scheduler_state.PeriodicCycleRetry:
                    pass
            self.assertEqual((0, 0), self._retained_rows())


    def test_sparse_candidates_advance_past_protected_pages_and_finish_cycle(self):
        ids = self._seed_tasks(5)
        fixture.protect_managed_tasks(ids[:4])
        with TemporaryDirectory() as directory, patch.object(retention, "_ARCHIVE_ROOT", Path(directory)), \
                patch.object(history, "_CANDIDATES", 2), patch.object(retention, "_MAX_BATCHES_PER_RUN", 1):
            first = store.cleanup_terminal_history(retention_days=7, archive=self.fail)
            self.assertEqual(0, first["deleted_tasks"])
            self.assertIsNotNone(first["next_cursor"])
            for _ in range(8):
                try:
                    retention.cleanup_once()
                    break
                except scheduler_state.PeriodicCycleRetry:
                    pass
            else:
                self.fail("a completed scan of protected pages kept the scheduler due")
            self.assertEqual((4, 0), self._retained_rows())
            self.assertEqual(1, len(list(Path(directory).glob("*.json.gz"))))


    def test_empty_batch_acquiring_a_task_invalidates_published_file(self):
        self._assert_new_batch_reference_preserved("task")


    def test_empty_batch_acquiring_a_finished_run_invalidates_published_file(self):
        self._assert_new_batch_reference_preserved("run")


    def test_empty_batch_acquiring_a_pending_projection_invalidates_published_file(self):
        self._assert_new_batch_reference_preserved("projection")
