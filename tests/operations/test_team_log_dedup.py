"""临时 JSONL 上验证 Team 延期日志的并发、重试与完整行边界。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
import uuid

from core.operations import run_log
from core.storage.operations import settlement_run_log as logs


class TeamLogDedupTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, '_LOG_ROOT', self.root))
        self.path = self.root / 'run.jsonl'
        self.history = ('{"message":"早期日志"}\n' * 500).encode()
        self.path.write_bytes(self.history)
        self.event = uuid.uuid4().hex
        self.receipt = {'id': 10, 'transition_event_uuid': self.event}
        self.payload = {
            'log_file': str(self.path), 'level': 'INFO', 'message': 'token=fake-secret',
            'task_id': 2, 'run_id': 3, 'event_uuid': self.event, 'event_id': 4,
            'event_type': 'run.requeued', 'stage': 'dispatch',
        }
        self.job = {
            'action_kind': 'run_log', 'resource_identity': self.event,
            'blocks_permit': False, 'receipt_id': self.receipt['id'],
        }
        self.detail = logs.capture_team_log(self.receipt, self.path)
        self.checkpoint = self.detail[logs.TEAM_LOG_CURSOR]
        self.existing = (json.dumps({'event_uuid': self.event}) + '\n').encode()

    def deliver(self):
        logs.append_log_once(self.job, self.payload, self.detail)

    def assert_full_scan_without_append(self):
        with patch.object(logs, '_contains_event', wraps=logs._contains_event) as scan, \
                patch.object(run_log, 'append') as append:
            self.deliver()
        self.assertEqual(0, scan.call_args.args[1])
        append.assert_not_called()

    def test_capture_reads_bounded_samples_and_never_creates_a_file(self):
        with patch.object(os, 'pread', wraps=os.pread) as read:
            detail = logs.capture_team_log(self.receipt, self.path)
        self.assertLessEqual(sum(call.args[1] for call in read.call_args_list), 4096)
        self.assertEqual(len(self.history), detail[logs.TEAM_LOG_CURSOR]['offset'])
        self.assertNotIn(str(self.path), str(detail))
        self.assertNotIn('早期日志', str(detail))
        missing = self.root / 'missing' / 'run.jsonl'
        self.assertEqual({}, logs.capture_team_log(self.receipt, missing))
        self.assertFalse(missing.parent.exists())
        with patch.object(os, 'pread', side_effect=OSError):
            self.assertEqual({}, logs.capture_team_log(self.receipt, self.path))

    def test_only_suffix_is_parsed_even_after_append_acknowledgement_loss(self):
        original = run_log.append

        def unconfirmed(**payload):
            self.assertTrue(original(**payload))
            return False

        with self.path.open('ab') as handle:
            handle.write(b'{"event_uuid":"earlier"}\n')
        with patch.object(logs, '_contains_event', wraps=logs._contains_event) as scan:
            with patch.object(run_log, 'append', side_effect=unconfirmed):
                with self.assertRaisesRegex(RuntimeError, 'run_log_append_unconfirmed'):
                    self.deliver()
            self.deliver()
        self.assertEqual([len(self.history)] * 2, [call.args[1] for call in scan.call_args_list])
        result = self.path.read_bytes()[len(self.history):].splitlines()
        self.assertEqual(['earlier', self.event], [json.loads(line)['event_uuid'] for line in result])
        self.assertNotIn(b'fake-secret', result[-1])
        self.assertIn(b'[REDACTED]', result[-1])

    def test_competing_workers_append_one_record_with_file_lock(self):
        import fcntl

        barrier = threading.Barrier(6)

        def compete(_):
            barrier.wait(timeout=5)
            self.deliver()

        with patch.object(fcntl, 'flock', wraps=fcntl.flock) as lock, \
                ThreadPoolExecutor(max_workers=6) as pool:
            list(pool.map(compete, range(6)))
        self.assertEqual([fcntl.LOCK_EX] * 6, [call.args[1] for call in lock.call_args_list])
        suffix = self.path.read_bytes()[len(self.history):]
        self.assertEqual(self.event, json.loads(suffix)['event_uuid'])

    def test_independent_events_dispatched_in_reverse_order_keep_their_own_offsets(self):
        with self.path.open('ab') as handle:
            handle.write(b'{"event_uuid":"other"}\n')
        second = uuid.uuid4().hex
        detail = logs.capture_team_log({'id': 11, 'transition_event_uuid': second}, self.path)
        job = {**self.job, 'receipt_id': 11, 'resource_identity': second}
        payload = {**self.payload, 'event_uuid': second, 'event_id': 5}
        for _ in range(2):
            logs.append_log_once(job, payload, detail)
            self.deliver()
        suffix = self.path.read_bytes()[len(self.history):].splitlines()
        self.assertEqual(['other', second, self.event], [json.loads(line)['event_uuid'] for line in suffix])

    def test_replacement_and_different_path_to_same_inode_force_full_scan(self):
        replacement = self.root / 'replacement'
        replacement.write_bytes(self.existing + self.history)
        replacement.replace(self.path)
        self.assert_full_scan_without_append()
        self.detail = logs.capture_team_log(self.receipt, self.path)
        alias = self.root / 'alias'
        os.link(self.path, alias)
        with self.path.open('ab') as handle:
            handle.write(b'{}\n')
        self.payload['log_file'] = str(alias)
        self.assert_full_scan_without_append()

    def test_truncation_and_regrowth_on_same_inode_force_full_scan(self):
        for content in (self.existing, self.existing + self.history):
            with self.subTest(size=len(content)):
                self.path.write_bytes(content)
                self.assertEqual(self.checkpoint['inode'], self.path.stat().st_ino)
                self.assert_full_scan_without_append()

    def test_incomplete_multibyte_tail_is_not_confirmed_or_joined_to_an_append(self):
        row = json.dumps({'message': '中文', 'event_uuid': self.event}, ensure_ascii=False).encode() + b'\n'
        split = row.index('中'.encode()) + 1
        with self.path.open('ab') as handle:
            handle.write(row[:split])
        self.assertEqual({}, logs.capture_team_log(self.receipt, self.path))
        with patch.object(logs, '_contains_event', wraps=logs._contains_event) as scan:
            with self.assertRaisesRegex(RuntimeError, 'run_log_incomplete_line'):
                self.deliver()
        self.assertEqual(0, scan.call_args.args[1])
        self.assertEqual(self.history + row[:split], self.path.read_bytes())
        with self.path.open('ab') as handle:
            handle.write(row[split:])
        self.deliver()
        self.assertEqual(self.history + row, self.path.read_bytes())

    def test_legacy_payload_never_supplies_a_trusted_cursor(self):
        self.path.write_bytes(self.existing + self.history)
        forged = logs.capture_team_log(self.receipt, self.path)
        self.payload.update(forged)
        for legacy in (None, {}, [], 'bad', {logs.TEAM_LOG_CURSOR: 9}):
            with self.subTest(legacy=legacy):
                self.detail = legacy
                self.assert_full_scan_without_append()

    def test_malformed_or_misbound_metadata_reverts_to_full_scan(self):
        self.path.write_bytes(self.existing + self.history)
        detail = logs.capture_team_log(self.receipt, self.path)
        for key, value in (
            ('offset', True), ('offset', -1), ('offset', 1), ('offset', 10**25),
            ('device', -1), ('inode', -1), ('event_uuid', 'other'), ('receipt_id', 77),
            ('sha256', 'bad'), ('ctime_ns', 0),
        ):
            with self.subTest(key=key, value=value):
                self.detail = {logs.TEAM_LOG_CURSOR: {**detail[logs.TEAM_LOG_CURSOR], key: value}}
                self.assert_full_scan_without_append()
