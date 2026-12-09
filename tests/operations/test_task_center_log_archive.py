"""日志正文归档与清理凭证的临时文件回归。"""
import base64
import gzip
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.operations import retention
from core.storage import postgres
from core.storage.operations import history, store
from tests.support_pg import PostgresTestCase
from tests.operations import test_task_center_retention_stream_store as fixtures


class RunLogArchiveTests(unittest.TestCase):
    metadata = {"version": 1, "created_at": "2026-12-09", "cutoff": "2026-12-02", "retention_days": 7}

    def setUp(self):
        self.directory = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.directory)
        self.task_root = self.root / "tasks"
        self.log = self.task_root / "task" / "runs" / "1" / "run.jsonl"
        self.log.parent.mkdir(parents=True)
        self.enterContext(patch.object(retention.task_run_log, "_LOG_ROOT", self.root))
        self.enterContext(patch.object(retention.task_run_log, "_TASK_LOG_ROOT", self.task_root))

    def archive(self, *, legacy=False, check_cancel=None):
        sections = {"tasks": [{"id": 11}], "runs": [{"id": 19, "task_id": 11, "log_file": str(self.log)}]}
        if legacy:
            return retention.archive_snapshot({**self.metadata, **sections}, archive_root=self.root / "archives")
        return retention.archive_snapshot_stream(self.metadata, sections, archive_root=self.root / "archives", check_cancel=check_cancel)

    def payload(self, receipt):
        with gzip.open(receipt["path"], "rt") as handle:
            return json.load(handle)

    def test_legacy_snapshot_without_metadata_keeps_valid_redacted_json(self):
        receipt = retention.archive_snapshot(
            {'tasks': [{'id': 11}], 'access_token': ['禁止归档']}, archive_root=self.root / 'archives',
        )
        self.assertEqual({'tasks': [{'id': 11}]}, self.payload(receipt))
        self.assertEqual({'tasks': 1}, receipt['counts'])

    def test_both_writers_preserve_exact_body_chunks_and_run_manifest(self):
        body = ('{"message":"中文长正文' + 'x' * 9000 + '"}\n').encode() * 100
        self.log.write_bytes(body)
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                receipt = self.archive(legacy=legacy)
                records = self.payload(receipt)["run_logs"]
                chunks = [r for r in records if r["kind"] == "chunk"]
                manifest = records[-1]
                self.assertGreater(len(chunks), 1)
                self.assertEqual(list(range(len(chunks))), [r["index"] for r in chunks])
                self.assertEqual(body, b''.join(base64.b64decode(r["data"]) for r in chunks))
                self.assertEqual((11, 19, len(body), hashlib.sha256(body).hexdigest()),
                                 (manifest["task_id"], manifest["run_id"], manifest["size"], manifest["sha256"]))
                self.assertTrue(manifest["available"])
                self.assertTrue(receipt["log_archive"]["verified"])

    def test_missing_log_has_explicit_unavailability_not_empty_complete_body(self):
        record = self.payload(self.archive())["run_logs"][-1]
        self.assertFalse(record["available"])
        self.assertEqual("missing_file", record["unavailable_reason"])
        self.assertIsNone(record["size"])
        self.assertIsNone(record["sha256"])

    def test_old_receipts_never_authorize_log_deletion(self):
        self.log.write_bytes(b'{}\n')
        self.assertEqual(0, retention.remove_native_task_logs([self.log]))
        self.assertTrue(self.log.exists())

    def test_changed_log_after_archive_is_preserved(self):
        self.log.write_bytes(b'{}\n')
        receipt = self.archive()
        self.log.write_bytes(b'{"changed":true}\n')
        self.assertEqual(0, retention.remove_native_task_logs([self.log], archive=receipt))
        self.assertTrue(self.log.exists())

    def test_verified_unchanged_log_is_removed_only_with_receipt(self):
        self.log.write_bytes(b'{}\n')
        receipt = self.archive()
        self.assertEqual(1, retention.remove_native_task_logs([self.log], archive=receipt))
        self.assertFalse(self.log.exists())

    def test_readback_failure_preserves_log_and_publishes_nothing(self):
        self.log.write_bytes(b'{}\n')
        with patch.object(retention, "_read_archive_digest", return_value=(0, 'bad')):
            with self.assertRaisesRegex(RuntimeError, "回读校验不一致"):
                self.archive()
        self.assertTrue(self.log.exists())
        self.assertEqual([], list((self.root / "archives").iterdir()))

    def test_unchanged_unreadable_source_records_identity_and_can_progress(self):
        self.log.mkdir()
        receipt = self.archive()
        manifest = self.payload(receipt)['run_logs'][-1]
        self.assertFalse(manifest['available'])
        self.assertEqual('unreadable_file', manifest['unavailable_reason'])
        self.assertIsNotNone(manifest['source_version'])
        self.assertIsNotNone(manifest['source_type'])
        retention.log_archive.validate_receipt(receipt)

    def test_unreadable_permission_change_invalidates_original_source_identity(self):
        self.log.write_bytes(b'{"message":"body"}\n')
        self.log.chmod(0o400)
        original = retention._read_archive_digest
        changed = False
        def mutate(handle, checkpoint):
            nonlocal changed
            result = original(handle, checkpoint)
            if not changed:
                changed = True
                self.log.chmod(0o600)
            return result
        from core.operations.log_archive import LogSnapshotChanged
        with patch.object(retention.log_archive, '_open', side_effect=PermissionError('测试不可读')), patch.object(retention, '_read_archive_digest', side_effect=mutate):
            with self.assertRaises(LogSnapshotChanged):
                self.archive()
        self.assertTrue(self.log.is_file())
        self.assertEqual([], list((self.root / 'archives').iterdir()))

    def test_unreadable_directory_replaced_by_body_is_not_published(self):
        self.log.mkdir()
        original = retention._read_archive_digest
        changed = False
        def mutate(handle, checkpoint):
            nonlocal changed
            result = original(handle, checkpoint)
            if not changed:
                changed = True
                self.log.rmdir()
                self.log.write_bytes(b'{"message":"new-body"}\n')
            return result
        from core.operations.log_archive import LogSnapshotChanged
        with patch.object(retention, '_read_archive_digest', side_effect=mutate):
            with self.assertRaises(LogSnapshotChanged):
                self.archive()
        self.assertTrue(self.log.is_file())
        self.assertEqual([], list((self.root / 'archives').iterdir()))

    def test_source_changed_during_readback_is_not_published(self):
        self.log.write_bytes(b'{}\n')
        original = retention._read_archive_digest
        changed = False
        def mutate(handle, checkpoint):
            nonlocal changed
            result = original(handle, checkpoint)
            if not changed:
                changed = True
                self.log.write_bytes(b'{"changed":true}\n')
            return result
        from core.operations.log_archive import LogSnapshotChanged
        with patch.object(retention, '_read_archive_digest', side_effect=mutate):
            with self.assertRaises(LogSnapshotChanged):
                self.archive()
        self.assertTrue(self.log.exists())
        self.assertEqual([], list((self.root / 'archives').iterdir()))

    def test_change_between_digest_and_unlink_is_preserved(self):
        self.log.write_bytes(b'{}\n')
        receipt = self.archive()
        original = retention.log_archive.validate_entry
        def mutate(*args, **kwargs):
            original(*args, **kwargs)
            self.log.write_bytes(b'{"changed":true}\n')
        with patch.object(retention.log_archive, 'validate_entry', side_effect=mutate):
            self.assertEqual(0, retention.remove_native_task_logs([self.log], archive=receipt))
        self.assertTrue(self.log.exists())

    def test_same_size_rewrite_with_restored_mtime_is_preserved(self):
        self.log.write_bytes(b'{"a":1}\n')
        receipt = self.archive()
        info = self.log.stat()
        self.log.write_bytes(b'{"a":2}\n')
        os.utime(self.log, ns=(info.st_atime_ns, info.st_mtime_ns))
        self.assertEqual(0, retention.remove_native_task_logs([self.log], archive=receipt))
        self.assertTrue(self.log.exists())

    def test_cancel_during_log_stream_preserves_log_and_publishes_nothing(self):
        self.log.write_bytes(b'x' * (2 * 1024 * 1024))
        calls = 0
        def cancel():
            nonlocal calls
            calls += 1
            if calls > 20:
                raise InterruptedError("测试取消")
        with self.assertRaisesRegex(InterruptedError, "测试取消"):
            self.archive(check_cancel=cancel)
        self.assertTrue(self.log.exists())
        self.assertEqual([], list((self.root / "archives").iterdir()))

    def test_large_file_reads_are_bounded_in_both_writers(self):
        self.log.write_bytes(b'x' * (5 * 1024 * 1024))
        original = os.read
        sizes = []
        def bounded(fd, size):
            sizes.append(size)
            self.assertLessEqual(size, 256 * 1024)
            return original(fd, size)
        for legacy in (False, True):
            with patch('os.read', side_effect=bounded), patch.object(Path, 'read_bytes', side_effect=AssertionError('禁止全文件读取')):
                self.archive(legacy=legacy)
        self.assertGreater(len(sizes), 20)


class RunLogArchiveStoreTests(PostgresTestCase):
    setUp = fixtures.TaskCenterRetentionStreamStoreTests.setUp
    _seed_task = fixtures.TaskCenterRetentionStreamStoreTests._seed_task
    _seed_run = fixtures.TaskCenterRetentionStreamStoreTests._seed_run
    _retained_rows = fixtures.TaskCenterRetentionStreamStoreTests._retained_rows

    def seed_log(self, root):
        task_id = self._seed_task()
        run_id = self._seed_run(task_id)
        log = root / 'tasks' / 'task' / 'runs' / '1' / 'run.jsonl'
        log.parent.mkdir(parents=True)
        log.write_bytes('{"message":"完整日志"}\n'.encode('utf-8'))
        with postgres.connect() as conn:
            conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET source_system='native_operations' WHERE id=%s", (task_id,))
            conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET log_file=%s WHERE id=%s", (str(log), run_id))
        return log

    def test_partial_event_pieces_do_not_duplicate_full_log(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = self.seed_log(root)
            with patch.object(retention, '_ARCHIVE_ROOT', root / 'archives'), patch.object(retention.task_run_log, '_LOG_ROOT', root), patch.object(history, '_EVENT_ROWS', 2):
                pieces = [retention._cleanup_batch(7, lambda: None) for _ in range(3)]
                payloads = []
                for piece in pieces:
                    with gzip.open(piece['archive']['path'], 'rt') as handle:
                        payloads.append(json.load(handle))
                self.assertEqual([0, 0, 1], [len([r for r in p.get('run_logs', []) if r['kind']=='manifest']) for p in payloads])
                self.assertTrue(log.exists())
                self.assertEqual((0, 0), self._retained_rows())

    def test_log_changed_at_database_commit_boundary_keeps_all_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = self.seed_log(root)
            original = history.Piece.commit
            def changed(piece, checkpoint, receipt=None):
                log.write_bytes(b'{"changed":true}\n')
                return original(piece, checkpoint, receipt)
            with patch.object(retention, '_ARCHIVE_ROOT', root / 'archives'), patch.object(retention.task_run_log, '_LOG_ROOT', root), patch.object(history.Piece, 'commit', changed):
                result = retention._cleanup_batch(7, lambda: None)
                self.assertTrue(result.get('retry'))
                self.assertEqual((1, 5), self._retained_rows())
                self.assertTrue(log.exists())
                self.assertEqual([], list((root / 'archives').iterdir()))

    def test_log_changed_after_publish_keeps_database_and_log(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            log = self.seed_log(root)
            original = retention.archive_snapshot_stream
            def changed(*args, **kwargs):
                receipt = original(*args, **kwargs)
                log.write_bytes(b'{"changed":true}\n')
                return receipt
            with patch.object(retention, '_ARCHIVE_ROOT', root / 'archives'), patch.object(retention.task_run_log, '_LOG_ROOT', root), patch.object(retention, 'archive_snapshot_stream', side_effect=changed):
                result = retention._cleanup_batch(7, lambda: None)
                self.assertTrue(result.get('retry'))
                self.assertEqual((1, 5), self._retained_rows())
                self.assertTrue(log.exists())
                self.assertEqual([], list((root / 'archives').iterdir()))
