"""批量存储边界专属回归：能力、失效和历史注入接缝。"""
from tests.storage_support.bulk_boundary_work import reject_sql_selection_override
from unittest import TestCase
from unittest.mock import MagicMock

from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from core.storage.operations.bulk_selection_sources import validate_result_filter
from tests.storage_support.bulk_boundary_work import (
    chunk_callback_boundary, control_callback_boundary, managed_claim_boundary,
)


class BulkBoundaryWorkTests(TestCase):
    def test_command_entry_callback_cannot_access_cursor_and_expires(self):
        facts = chunk_callback_boundary()
        self.assertEqual((7,), facts["chunk"])
        self.assertFalse(facts["cursor"])
        self.assertFalse(facts["commit"])
        self.assertTrue(facts["expired"])
        self.assertEqual(([{"target": 7, "status": "updated"}], False, "updated"), facts["result"])

    def test_command_callback_failure_invalidates_work_before_rollback(self):
        facts = chunk_callback_boundary(fail=True)
        self.assertEqual("callback failure", facts["error"])
        self.assertTrue(facts["expired"])
        self.assertNotIn("result", facts)

    def test_control_work_exposes_only_domain_cancel_and_expires(self):
        facts = control_callback_boundary()
        self.assertFalse(facts["cursor"])
        self.assertTrue(facts["expired"])
        self.assertTrue(facts["original_connection"])
        self.assertEqual((4,), facts["identity"])
        self.assertEqual({"status": "cancelled"}, facts["result"])

    def test_freeze_domain_rejects_sql_and_preserves_repository_replacement(self):
        repository = MagicMock()
        repository.freeze_selection.return_value = {"state": "ready"}
        self.assertEqual({"state": "ready"}, freeze_account_selection(
            9, owner_id="owner", fence=2, preflight_policy="plan_check_db_v1", repository=repository))
        repository.freeze_selection.assert_called_once_with(
            9, owner_id="owner", fence=2, preflight_policy="plan_check_db_v1")
        with self.assertRaises(TypeError):
            reject_sql_selection_override(9)
        with self.assertRaises(TypeError):
            freeze_account_selection(9, params=())

    def test_result_validation_does_not_return_sql(self):
        self.assertIsNone(validate_result_filter({"result_filters": {"query_outcome": "failed"}}))
        with self.assertRaises(ValueError):
            validate_result_filter({"result_filters": {"unreviewed": "failed"}})

    def test_fact_work_keeps_dynamic_managed_claim_and_original_transaction(self):
        facts = managed_claim_boundary()
        self.assertTrue(facts["same_work"])
        self.assertFalse(facts["cursor"])
        self.assertTrue(facts["original_connection"])
        self.assertEqual({"id": 8}, facts["result"])
        self.assertEqual(6, facts["claim_run"])
        self.assertEqual(6, facts["lock_run"])
        self.assertTrue(facts["claim_lock"])

    def test_unicode_fallback_uses_finite_read_only_work_and_expires(self):
        from tests.storage_support.bulk_boundary_work import fallback_preflight_boundary
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                facts = fallback_preflight_boundary(legacy=legacy)
                self.assertEqual([{'target_id': 31, 'status': 'ready'}], facts['result'])
                self.assertTrue(facts['original_connection'])
                self.assertEqual([{'id': 31, 'target_id': 7}], facts['targets'])
                self.assertEqual({'auto_refresh_at_enabled': False}, facts['settings'])
                self.assertFalse(facts['cursor'])
                self.assertTrue(facts['expired'])
