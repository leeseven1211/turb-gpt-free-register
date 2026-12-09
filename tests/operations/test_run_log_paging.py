"""任务日志完整行分页、全文过滤和完整导出的回归。"""
from __future__ import annotations

import json
import logging
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.operations import run_log


class RunLogPagingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.path = self.root / 'run.jsonl'
        self.enterContext(patch.object(run_log, '_LOG_ROOT', self.root))

    def write(self, rows):
        self.path.write_bytes(b''.join((json.dumps(row, ensure_ascii=False) + '\n').encode() for row in rows))

    def test_large_historical_line_survives_byte_window_and_multibyte_cursor(self):
        message = '异常堆栈\n' + '中文追踪' * 18000
        self.write([{'message': message}, {'message': '后续记录'}])
        first = run_log.read_incremental(self.path, cursor=0, limit=1, max_bytes=4096)
        self.assertEqual(message, first['items'][0]['message'])
        self.assertEqual(0, first['start_cursor'])
        self.assertTrue(first['has_after'])
        second = run_log.read_incremental(self.path, cursor=first['end_cursor'], limit=1)
        self.assertEqual(['后续记录'], [item['message'] for item in second['items']])
        self.assertEqual(self.path.stat().st_size, second['end_cursor'])
        self.assertFalse(second['has_after'])

    def test_tail_and_before_pages_keep_complete_boundaries_and_order(self):
        self.write([{'message': f'记录{number}'} for number in range(7)])
        tail = run_log.read_incremental(self.path, limit=2)
        self.assertEqual(['记录5', '记录6'], [row['message'] for row in tail['items']])
        self.assertTrue(tail['has_before'])
        previous = run_log.read_incremental(self.path, before=tail['start_cursor'], limit=2)
        self.assertEqual(['记录3', '记录4'], [row['message'] for row in previous['items']])
        self.assertEqual(tail['start_cursor'], previous['end_cursor'])
        self.assertTrue(previous['has_after'])
        with self.assertRaises(ValueError):
            run_log.read_incremental(self.path, cursor=0, before=10)

    def test_unfinished_last_line_is_retried_after_newline_arrives(self):
        self.write([{'message': '完整记录'}])
        boundary = self.path.stat().st_size
        with self.path.open('ab') as handle:
            handle.write('{"message":"未完成中文'.encode())
        page = run_log.read_incremental(self.path, cursor=0)
        self.assertEqual(['完整记录'], [row['message'] for row in page['items']])
        self.assertEqual(boundary, page['next_cursor'])
        self.assertEqual('incomplete_last_line', page['unavailable_reason'])
        with self.path.open('ab') as handle:
            handle.write('"}\n'.encode())
        self.assertEqual('未完成中文', run_log.read_incremental(self.path, cursor=boundary)['items'][0]['message'])

    def test_full_file_plain_text_filter_finds_old_records_and_previous_matches(self):
        self.write([{'message': '早期 [异常].*', 'stage': 'network'}] +
                   [{'message': '普通' * 3000, 'stage': 'page'} for _ in range(110)] +
                   [{'message': '末尾 [异常].*', 'stage': 'network'}])
        page = run_log.read_incremental(self.path, q='[异常].*', stage='network', limit=1, max_bytes=4096)
        self.assertEqual(['末尾 [异常].*'], [row['message'] for row in page['items']])
        self.assertTrue(page['has_before'])
        old = run_log.read_incremental(self.path, before=page['start_cursor'], q='[异常].*', stage='network', limit=1)
        self.assertEqual(['早期 [异常].*'], [row['message'] for row in old['items']])
        self.assertFalse(old['has_before'])
        self.assertTrue(old['has_after'])

    def test_long_capture_keeps_order_and_redacts_before_splitting(self):
        original = '追踪\n' * 4000 + ' token=private-secret-value ' + '结束\n' * 4000
        self.assertTrue(run_log.append(self.path, level='ERROR', message=original, fields={'deep': {'stack': '栈' * 65000}}))
        rows = run_log.read_incremental(self.path, cursor=0, max_bytes=2_000_000)['items']
        self.assertGreater(len(rows), 1)
        self.assertEqual(list(range(1, len(rows) + 1)), [row['part'] for row in rows])
        self.assertEqual({len(rows)}, {row['parts'] for row in rows})
        self.assertEqual(1, len({row['capture_id'] for row in rows}))
        self.assertEqual(original.replace('token=private-secret-value', 'token=[REDACTED]'), ''.join(row['message'] for row in rows))
        self.assertNotIn('private-secret-value', self.path.read_text())
        self.assertTrue(any(row.get('truncations') for row in rows))
        self.assertTrue(any(item['reason'] == 'field_text_limit' for row in rows for item in row.get('truncations', [])))
        self.assertEqual(4000, len(run_log.redact_text('x' * 5000)))

    def test_download_streams_full_redacted_text_and_jsonl(self):
        message = '完整堆栈\n' * 3000
        self.write([{'ts': '2026-12-09T00:00:00Z', 'level': 'ERROR', 'stage': 'network', 'message': message},
                    {'message': 'token=private-value-123', 'stage': 'page'}])
        text = ''.join(run_log.iter_export(self.path, format='text', q='完整'))
        self.assertIn(message, text)
        self.assertNotIn('private-value', text)
        rows = [json.loads(line) for line in run_log.iter_export(self.path, format='jsonl')]
        self.assertEqual(message, rows[0]['message'])
        self.assertIn('[REDACTED]', rows[1]['message'])

    def test_text_export_preserves_leading_stack_whitespace_without_context(self):
        message = '\n    Traceback\n  frame'
        self.write([{'message': message}])
        self.assertEqual(message + '\n', ''.join(run_log.iter_export(self.path, format='text')))

    def test_missing_and_outside_paths_have_explicit_reasons(self):
        self.assertEqual('not_configured', run_log.read_incremental(None)['unavailable_reason'])
        self.assertEqual('file_missing', run_log.read_incremental(self.path)['unavailable_reason'])
        self.assertEqual('path_rejected', run_log.read_incremental('/outside/private.log')['unavailable_reason'])
        with self.assertRaises(FileNotFoundError):
            run_log.iter_export(self.path, format='text')

    def test_capture_filter_finds_literal_keyword_across_part_boundary(self):
        original = 'a' * 7993 + ' token=private-cross-boundary ' + '中文\n堆栈' * 2500
        self.assertTrue(run_log.append(self.path, level='ERROR', message=original))
        page = run_log.read_incremental(self.path, q='token=[REDACTED]')
        self.assertTrue(page['items'])
        self.assertTrue(all(row.get('capture_id') for row in page['items']))
        self.assertNotIn('private-cross-boundary', self.path.read_text())
        multiline = run_log.read_incremental(self.path, q='中文\n堆栈')
        self.assertTrue(multiline['items'])

    def test_empty_filtered_previous_page_has_a_stable_terminal_boundary(self):
        self.write([{'message': '无匹配'}, {'message': '唯一匹配'}])
        tail = run_log.read_incremental(self.path, q='唯一')
        old = run_log.read_incremental(self.path, before=tail['start_cursor'], q='唯一')
        self.assertEqual([], old['items'])
        self.assertEqual(0, old['start_cursor'])
        self.assertFalse(old['has_before'])
        self.assertTrue(old['has_after'])

    def test_reading_capture_does_not_redact_a_partial_redaction_marker_again(self):
        original = 'x' * 7990 + ' token=private-marker-boundary ' + '尾部' * 4000
        run_log.append(self.path, level='ERROR', message=original)
        rows = run_log.read_incremental(self.path, cursor=0)['items']
        self.assertEqual(original.replace('token=private-marker-boundary', 'token=[REDACTED]'),
                         ''.join(row['message'] for row in rows))
