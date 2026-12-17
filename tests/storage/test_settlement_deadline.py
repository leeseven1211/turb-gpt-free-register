"""Offline tests: no dotenv, sockets, PostgreSQL or pool creation."""
from tests.storage_support import postgres_contract_probes
import time
import unittest
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

from core.storage import postgres


class SettlementDeadlineTests(unittest.TestCase):
    def test_checkout_timeout_logs_wait_without_connection_target(self):
        from psycopg_pool import PoolTimeout

        @contextmanager
        def timed_out(**_kwargs):
            raise PoolTimeout('postgresql://private-user:private-password@unit.invalid/test_deadline')
            yield

        pool = MagicMock()
        pool.connection = timed_out
        with patch.object(postgres, '_pool_for', return_value=pool), \
                self.assertLogs('core.postgres_store', level='WARNING') as captured:
            with self.assertRaises(PoolTimeout):
                with postgres_contract_probes.deadline_checkout():
                    self.fail('超时后仍进入数据库上下文')
        message = captured.records[0].getMessage()
        self.assertRegex(message, r'\bdb_pool_checkout_timeout\b.*\bcheckout_ms=\d')
        self.assertNotIn('private', message)

    def test_expired_deadline_never_checks_out_or_creates_pool(self):
        with patch.object(postgres, '_pool_for') as factory, patch.object(postgres, '_guard_production_database'):
            with self.assertRaises(TimeoutError):
                with postgres_contract_probes.deadline_checkout(deadline=time.monotonic() - 1):
                    self.fail('expired work entered connection')
            factory.assert_not_called()

    def test_deadlines_do_not_fragment_pool_keys_and_scoped_timeouts(self):
        conn = MagicMock()
        pool = MagicMock()
        pool.connection.return_value.__enter__.return_value = conn
        with patch.object(postgres, '_pool_for', return_value=pool) as factory, patch.object(postgres, '_guard_production_database'):
            for seconds in (2, 3):
                with postgres_contract_probes.deadline_checkout(deadline=time.monotonic() + seconds):
                    pass
            for call in factory.call_args_list:
                self.assertNotIn('deadline', call.args[1])
            for call in pool.connection.call_args_list:
                self.assertGreater(call.kwargs['timeout'], 0)
                self.assertLessEqual(call.kwargs['timeout'], 3)
            sql = str(conn.cursor.return_value.__enter__.return_value.execute.call_args_list)
            self.assertIn('statement_timeout', sql)
            self.assertIn('lock_timeout', sql)
            self.assertIn('true', sql)

    def test_nested_connect_inherits_origin_deadline_without_new_pool_key(self):
        from core.storage.operations import common
        from core.operations.settlement_contracts import SettlementDomain
        domain=SettlementDomain('postgresql://unit.invalid/inherited','test_operations','test_records','unit')
        with common.settlement_scope(domain,deadline=time.monotonic()-1), \
             patch.object(postgres,'_pool_for') as factory:
            with self.assertRaises(TimeoutError):
                with postgres_contract_probes.deadline_checkout(inherited=True):
                    self.fail('nested expired SQL entered checkout')
            factory.assert_not_called()


class PoolCheckoutDiagnosticsTests(unittest.TestCase):
    def test_fast_checkout_does_not_sample_stats(self):
        pool = MagicMock()
        with patch.object(postgres, '_pool_for', return_value=pool), \
                patch('core.storage.postgres_connections.time') as clock:
            clock.monotonic.return_value = 1.0
            with postgres_contract_probes.deadline_checkout():
                pass
        pool.get_stats.assert_not_called()

    def test_samples_slow_checkout_before_use_and_reports_scope_on_return(self):
        pool = MagicMock()
        pool.get_stats.return_value = {
            'pool_size': 8, 'pool_max': 12, 'pool_available': 0, 'requests_waiting': 3,
            'dsn': 'private', 'application_name': 'private', 'requests_num': 1000,
        }
        with patch.object(postgres, '_pool_for', return_value=pool), \
                patch('core.storage.postgres_connections.time') as clock, \
                self.assertLogs('core.postgres_store', level='WARNING') as captured:
            clock.monotonic.return_value = 2.0

            def acquired():
                clock.monotonic.return_value += 0.25
                return MagicMock()

            pool.connection.return_value.__enter__.side_effect = acquired
            with postgres_contract_probes.deadline_checkout():
                pool.get_stats.assert_called_once_with()
                pool.get_stats.return_value['pool_available'] = 5
                clock.monotonic.return_value += 0.125
        self.assertEqual(len(captured.records), 1)
        message = captured.records[0].getMessage()
        self.assertIn('code=db_pool_checkout_slow checkout_ms=250.0', message)
        self.assertIn('pool_sample=acquired', message)
        self.assertIn('borrow_ms=125.0', message)
        self.assertIn('pool_size=8 pool_max=12 pool_available=0 requests_waiting=3', message)
        self.assertNotIn('private', message)
        self.assertNotIn('requests_num', message)
        pool.get_stats.assert_called_once_with()
        pool.pop_stats.assert_not_called()

    def test_timeout_whitelists_present_counts_and_keeps_driver_error(self):
        from psycopg_pool import PoolTimeout

        pool = MagicMock()
        original = PoolTimeout('private')
        pool.connection.return_value.__enter__.side_effect = original
        pool.get_stats.return_value = {
            'pool_max': 'private', 'pool_available': -1, 'pool_size': True, 'requests_waiting': 4,
        }
        with patch.object(postgres, '_pool_for', return_value=pool), \
                self.assertLogs('core.postgres_store', level='WARNING') as captured, \
                self.assertRaises(PoolTimeout) as result:
            with postgres_contract_probes.deadline_checkout():
                self.fail('借用超时后仍进入连接上下文')
        self.assertIs(result.exception, original)
        message = captured.records[0].getMessage()
        self.assertIn('code=db_pool_checkout_timeout checkout_ms=', message)
        self.assertIn('pool_sample=timeout requests_waiting=4', message)
        for excluded in ('private', 'pool_max=', 'pool_available=', 'pool_size=', 'borrow_ms='):
            self.assertNotIn(excluded, message)

    def test_unavailable_stats_preserve_original_error_and_timeout_log(self):
        from psycopg_pool import PoolTimeout

        pool = MagicMock()
        original = PoolTimeout('private failure')
        pool.connection.return_value.__enter__.side_effect = original
        pool.get_stats.side_effect = RuntimeError('private statistics error')
        with patch.object(postgres, '_pool_for', return_value=pool), \
                self.assertLogs('core.postgres_store', level='WARNING') as captured, \
                self.assertRaises(PoolTimeout) as result:
            with postgres_contract_probes.deadline_checkout():
                self.fail('借用超时后仍进入连接上下文')
        self.assertIs(result.exception, original)
        message = captured.records[0].getMessage()
        self.assertIn('code=db_pool_checkout_timeout checkout_ms=', message)
        self.assertNotIn('private', message)
