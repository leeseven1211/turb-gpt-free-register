"""Admission preserves fairness while omitting an unused cursor read on denial."""
from __future__ import annotations
from tests.storage_support import admission_cursor_probe as admission_probe

from contextlib import ExitStack, nullcontext
import unittest
from unittest.mock import patch

from core.storage.operations import permits


class AdmissionCursorChecks(unittest.TestCase):
    def admit(self, *, occupied=0, policy_blocks=(), last_type="", active=False):
        return admission_probe.admit(occupied=occupied, policy_blocks=policy_blocks, last_type=last_type, active=active)

    def test_capacity_denied_records_request_and_reason_without_fairness_cursor_read(self):
        result, statements = self.admit(occupied=4)
        self.assertEqual({'blocked_by': ['global_capacity']}, result)
        self.assertEqual(1, sum(sql.startswith('INSERT INTO operation_execution_requests') for sql, _ in statements))
        request = next(params for sql, params in statements if sql.startswith('INSERT INTO operation_execution_requests'))
        self.assertIn('["global_capacity"]', request)
        self.assertFalse(any(sql.startswith('UPDATE operation_execution_requests') for sql, _ in statements))
        self.assertFalse(any('operation_execution_dispatch_cursor' in sql for sql, _ in statements))
        self.assertFalse(any(sql.startswith('SELECT task_type, batches') for sql, _ in statements))
        self.assertFalse(any(sql.startswith('SELECT execution_key,task_type,batch_key') for sql, _ in statements))

    def test_policy_or_active_denials_do_not_read_cursor(self):
        for kwargs, expected in (({'policy_blocks': ['migration']}, ['migration']),
                                 ({'active': True}, ['execution_active'])):
            with self.subTest(kwargs=kwargs):
                result, statements = self.admit(**kwargs)
                self.assertEqual(expected, result['blocked_by'])
                self.assertFalse(any(sql.startswith('SELECT task_type, batches') for sql, _ in statements))

    def test_available_capacity_preserves_persisted_type_fairness(self):
        result, statements = self.admit(last_type='live_check')
        self.assertEqual({'blocked_by': ['fairness_turn']}, result)
        sql = [item[0] for item in statements]
        cursor = [i for i, value in enumerate(sql) if value.startswith('SELECT task_type, batches')]
        ready = [i for i, value in enumerate(sql) if value.startswith('SELECT execution_key,task_type,batch_key')]
        self.assertEqual(1, len(cursor))
        self.assertEqual(1, len(ready))
        self.assertLess(cursor[0], ready[0])

    def test_available_fair_turn_still_claims_and_persists_permit(self):
        result, statements = self.admit(last_type='token_refresh')
        self.assertEqual([], result['blocked_by'])
        self.assertEqual({'id': 12}, result['claimed_run'])
        self.assertEqual(7, result['policy_revision'])
        self.assertEqual('execution', result['execution_id'])
        self.assertTrue(result['permit_id'])
        self.assertEqual(1, sum(sql.startswith('INSERT INTO operation_execution_permits') for sql, _ in statements))
        self.assertEqual(1, sum(sql.startswith('UPDATE operation_execution_dispatch_cursor') for sql, _ in statements))
        self.assertEqual(1, sum(sql.startswith('SELECT task_type, batches') for sql, _ in statements))
        self.assertFalse(any(sql.startswith('INSERT INTO operation_execution_dispatch_cursor') for sql, _ in statements))
        self.assertEqual(1, sum('bool_or(' in sql and 'sum(' in sql for sql, _ in statements))
