"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from tests.storage_support import settlement_borrowed_scope as probes


class BorrowedScopeCursorTestsPart1:
    def test_budget_configuration_uses_one_command_and_preserves_native_lock_budget(self):
        with probes.borrowed_scope() as probe:
            result = probe.combined_budget_configuration()
            self.assertEqual(2, result["configuration_commands"])
            self.assertGreater(result["active_statement_ms"], 100)
            self.assertLessEqual(result["active_statement_ms"], 500)
            self.assertEqual(100, result["active_lock_ms"])
            self.assertTrue(result["restored"])

    def test_short_lock_timeout_does_not_shorten_unlocked_statement(self):
        with probes.borrowed_scope() as probe:
            probe.set_short_lock_timeout()
            probe.scoped_sleep()
            self.assertEqual(("2s", "20ms"), probe.timeouts())

    def test_idle_borrowed_connection_retains_callers_transaction(self):
        with probes.borrowed_scope() as probe:
            self.assertEqual(probes.IDLE, probe.transaction_status)
            transaction_id = probe.scoped_transaction_id()
            self.assertEqual(probes.INTRANS, probe.transaction_status)
            self.assertEqual(transaction_id, probe.transaction_id())

    def test_existing_statement_budget_remains_stricter_than_scope(self):
        with probes.borrowed_scope() as probe:
            before = probe.set_strict_statement_timeout()
            with self.assertRaises(probes.QueryCanceled):
                probe.scoped_sleep()
            self.assertEqual(before, probe.timeouts(transaction=True))

    def test_existing_deadline_wrapper_retains_earlier_budget(self):
        with probes.borrowed_scope() as probe:
            transaction_id = probe.transaction_id()
            with self.assertRaises(probes.QueryCanceled):
                probe.scoped_sleep(earlier_deadline=True)
            self.assertEqual(transaction_id, probe.transaction_id())
