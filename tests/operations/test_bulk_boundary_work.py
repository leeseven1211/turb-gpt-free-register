"""批量存储边界专属回归：业务回调能力、失效和历史注入接缝。"""
from unittest import TestCase
from unittest.mock import MagicMock, patch

from core.storage.operations import bulk_mutations, bulk_work, bulk_control_work
from core.storage.operations.bulk_fact_work import bulk_fact_work
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from core.storage.operations.bulk_selection_sources import validate_result_filter


class BulkBoundaryWorkTests(TestCase):
    def test_command_entry_callback_cannot_access_cursor_and_expires(self):
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchone.return_value = None
        captured = []

        def apply(chunk, parameters, *, conn):
            captured.append(conn)
            self.assertEqual((7,), chunk)
            self.assertFalse(hasattr(conn, "cursor"))
            self.assertFalse(hasattr(conn, "commit"))
            return [{"target": 7, "status": "updated"}]

        with patch.object(bulk_mutations.common, "_connect") as connect, patch.object(
            bulk_mutations, "_chunk_command", return_value={"chunk": [7]}
        ), patch.object(bulk_mutations, "_execution_fence"):
            connect.return_value.__enter__.return_value = connection
            result = bulk_mutations.execute_chunk(3, 0, run_id=5, execution_id="worker",
                                                  apply_chunk=apply, parameters={})
        self.assertEqual(([{"target": 7, "status": "updated"}], False, "updated"), result)
        with self.assertRaisesRegex(RuntimeError, "已退出"):
            bulk_work._connection(captured[0])

    def test_command_callback_failure_invalidates_work_before_rollback(self):
        connection = MagicMock()
        connection.cursor.return_value.__enter__.return_value.fetchone.return_value = None
        captured = []

        def apply(chunk, parameters, *, conn):
            captured.append(conn)
            raise RuntimeError("callback failure")

        with patch.object(bulk_mutations.common, "_connect") as connect, patch.object(
            bulk_mutations, "_chunk_command", return_value={"chunk": [7]}
        ), patch.object(bulk_mutations, "_execution_fence"):
            connect.return_value.__enter__.return_value = connection
            with self.assertRaisesRegex(RuntimeError, "callback failure"):
                bulk_mutations.execute_chunk(3, 0, run_id=5, execution_id="worker",
                                             apply_chunk=apply, parameters={})
        with self.assertRaisesRegex(RuntimeError, "已退出"):
            bulk_work._connection(captured[0])

    def test_control_work_exposes_only_domain_cancel_and_expires(self):
        connection = object()
        with bulk_control_work.control_scope(connection) as work, patch(
            "core.storage.operations.store.request_run_cancel", return_value={"status": "cancelled"}
        ) as cancel:
            self.assertFalse(hasattr(work, "cursor"))
            self.assertEqual({"status": "cancelled"}, work.cancel_run(4, reason="test"))
            cancel.assert_called_once_with(4, reason="test", conn=connection)
        with self.assertRaisesRegex(RuntimeError, "已退出"):
            work.cancel_run(4, reason="test")

    def test_freeze_domain_rejects_sql_and_preserves_repository_replacement(self):
        repository = MagicMock()
        repository.freeze_selection.return_value = {"state": "ready"}
        self.assertEqual({"state": "ready"}, freeze_account_selection(
            9, owner_id="owner", fence=2, preflight_policy="plan_check_db_v1", repository=repository))
        repository.freeze_selection.assert_called_once_with(
            9, owner_id="owner", fence=2, preflight_policy="plan_check_db_v1")
        with self.assertRaises(TypeError):
            freeze_account_selection(9, where_sql="TRUE")
        with self.assertRaises(TypeError):
            freeze_account_selection(9, params=())

    def test_result_validation_does_not_return_sql(self):
        self.assertIsNone(validate_result_filter({"result_filters": {"query_outcome": "failed"}}))
        with self.assertRaises(ValueError):
            validate_result_filter({"result_filters": {"unreviewed": "failed"}})

    def test_fact_work_keeps_dynamic_managed_claim_and_original_transaction(self):
        connection = object()
        work = bulk_fact_work(connection)
        self.assertIs(work, bulk_fact_work(work))
        self.assertFalse(hasattr(work, "cursor"))
        with patch("core.storage.operations.bulk_execution.managed_identity", return_value=8), patch(
            "core.storage.operations.bulk.ensure_managed_claim", return_value={"id": 8}
        ) as claim, patch("core.storage.operations.bulk_execution.lock_run_account_then_task") as lock:
            self.assertEqual({"id": 8}, work.lock_run(6, claim=True))
        claim.assert_called_once_with(connection, 6)
        lock.assert_called_once_with(connection, 6, claim=True)
