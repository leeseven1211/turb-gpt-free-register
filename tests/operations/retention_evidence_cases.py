"""流式归档的evidence回归。"""
import gzip
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from core.operations import retention
from core.storage.operations import history, store
from tests.storage_support import operations_stream_mutations as fixture


class RetentionEvidenceCases:
    def test_primary_evidence_outlives_event_pages_and_final_piece_can_exceed_page_limit(self):
        task_id, run_id, ids = self._seed_diagnostic_history()
        diagnostic = self._record_primary_events(run_id, ids[:4])
        snapshots = []
        with patch.object(history, '_EVENT_ROWS', 1):
            first = store.cleanup_terminal_history(retention_days=7, archive=snapshots.append)
            self.assertEqual(0, first['deleted_tasks'])
            self.assertEqual(ids[4:], [row['id'] for row in snapshots[0]['events']])
            rows = fixture.event_evidence_tokens(task_id, run_id)
            self.assertEqual(diagnostic['basis']['evidence_tokens'], [row[0] for row in rows])
            from core.operations import query_service

            detail = query_service.get_operation(task_id, include_events=False)
            self.assertEqual('ready', detail['diagnostic_state'])
            self.assertEqual(diagnostic, detail['diagnostic'])
            final = store.cleanup_terminal_history(retention_days=7, archive=snapshots.append)
        self.assertEqual(1, final['deleted_tasks'])
        self.assertEqual(ids[:4], [row['id'] for row in snapshots[-1]['events']])
        self.assertEqual(diagnostic, snapshots[-1]['runs'][0]['diagnostic'])
        self.assertEqual(1, snapshots[-1]['runs'][0]['diagnostic_revision'])
        self.assertEqual((0, 0), self._retained_rows())


    def test_promoting_selected_event_before_run_snapshot_retries_partial_piece(self):
        _, run_id, ids = self._seed_diagnostic_history()
        self._record_primary_events(run_id, ids[-1:])
        select_events = history._event_piece

        def select_then_correct(task_ids):
            versions, partial = select_events(task_ids)
            self.assertTrue(partial)
            self._record_primary_events(run_id, [versions[0][0]])
            return versions, partial

        with patch.object(history, '_EVENT_ROWS', 1), patch.object(history, '_event_piece', side_effect=select_then_correct):
            result = store.cleanup_terminal_history(retention_days=7, archive=lambda _: None)
        self.assertTrue(result.get('retry'))
        self.assertEqual((1, 5), self._retained_rows())


    def test_final_piece_retries_if_diagnostic_revision_changes_after_archive(self):
        _, run_id, ids = self._seed_diagnostic_history()
        self._record_primary_events(run_id, ids[:1])

        def correct_after_archive(snapshot):
            self.assertEqual(1, snapshot['runs'][0]['diagnostic_revision'])
            self._record_primary_events(run_id, ids[-1:])

        result = store.cleanup_terminal_history(retention_days=7, archive=correct_after_archive)
        self.assertTrue(result.get('retry'))
        self.assertEqual((1, 5), self._retained_rows())
        with TemporaryDirectory() as directory, patch.object(retention, '_ARCHIVE_ROOT', Path(directory)):
            final = retention._cleanup_batch(7, lambda: None)
            self.assertEqual(1, final['deleted_tasks'])
            with gzip.open(final['archive']['path'], 'rt') as handle:
                snapshot = json.load(handle)
        self.assertEqual(2, snapshot['runs'][0]['diagnostic_revision'])
        self.assertEqual(ids, [event['id'] for event in snapshot['events']])
        self.assertEqual((0, 0), self._retained_rows())
