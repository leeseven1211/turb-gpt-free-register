"""真实 PostgreSQL 验证批量实体映射、固定 SQL 次数与外层事务回滚。"""

import uuid
from unittest.mock import patch

from core.storage.operations import bulk, bulk_mutations
from tests.support_pg import PostgresTestCase
from tests.storage_support import bulk_lifecycle_facts, orm_bulk_support
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.storage_support.integration_private_facts import operations_bulk_freeze_selection


class BulkOrmTests(PostgresTestCase):
    def setUp(self):
        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        bulk_mutations.init()
        orm_bulk_support.prime_selection_mapping()

    def selection(self, key=None):
        return bulk.create_selection(
            request_key=key or uuid.uuid4().hex,
            source={"kind": "ids", "ids": [987654321]},
            operation_key="plan_check",
            config_revision="test-v1",
            parameters={},
        )

    def test_selection_create_lookup_failure_and_idempotency_are_mapped(self):
        key = uuid.uuid4().hex
        with mapped_operations() as mapped, query_count() as queries:
            selected = self.selection(key)
        self.assertEqual(queries.count, 3)
        self.assertIn("operation_selections", mapped["write"])
        self.assertEqual(selected["id"], self.selection(key)["id"])
        with mapped_operations() as mapped, query_count() as queries:
            self.assertEqual(bulk.find_selection_request(key)["id"], selected["id"])
            self.assertTrue(bulk.fail_selection(selected["id"], error_code="synthetic"))
            self.assertFalse(bulk.fail_selection(selected["id"], error_code="synthetic"))
        self.assertEqual(queries.count, 3)
        self.assertIn("operation_selections", mapped["select"])
        self.assertEqual(orm_bulk_support.raw_selection(selected["id"])["status"], "failed")

    def test_command_preserves_outer_transaction(self):
        key = uuid.uuid4().hex
        args = dict(
            operation="synthetic",
            request_key_hash=key,
            payload_hash="payload",
            input_targets=[1, 1],
            targets=[1],
            parameters={"nested": [1, None]},
            chunk_size=1,
            duplicate_count=1,
        )
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with orm_bulk_support.command_transaction() as work:
                with mapped_operations() as mapped, query_count() as queries:
                    command, reused = work.create_command(**args)
                self.assertFalse(reused)
                self.assertEqual(queries.count, 3)
                self.assertIn("operation_bulk_mutation_commands", mapped["write"])
                self.assertEqual(
                    work.get_command(command["id"])["parameters"], {"nested": [1, None]}
                )
                raise RuntimeError("rollback")
        self.assertEqual(orm_bulk_support.command_count(key), 0)

    def test_batch_round_and_control_preserve_fixed_statements(self):
        selected = operations_bulk_freeze_selection(self.selection()["id"])
        settings = {"config_revision": "test-v1", "effective_settings": {}}
        with patch("core.bulk_operations.catalog.capture_settings", return_value=settings):
            with mapped_operations() as mapped, query_count() as queries:
                batch = bulk.create_batch(
                    request_key=uuid.uuid4().hex,
                    selection_id=selected["id"],
                    selection_revision=1,
                    operation_key="plan_check",
                    parameters={},
                    config_revision="test-v1",
                )
        self.assertEqual(queries.count, 8)
        self.assertIn("operation_batch_controls", mapped["write"])
        self.assertIn("operation_batch_rounds", mapped["write"])
        with mapped_operations() as mapped:
            command = bulk.request_control(
                batch["id"], request_key=uuid.uuid4().hex, action="pause", expected_control_revision=1
            )
            self.assertEqual(command["state"], "completed")
            retry = bulk.create_round(
                batch["id"],
                request_key=uuid.uuid4().hex,
                source={"view": "current"},
                selection={"kind": "all"},
            )
            self.assertEqual(bulk.freeze_round(retry["id"])["target_count"], 1)
            self.assertEqual(len(bulk.list_rounds(batch["id"], limit=1)["items"]), 1)
        self.assertIn("operation_batch_control_commands", mapped["write"])

    def test_inline_receipts_keep_the_first_committed_result(self):
        command, reused = bulk_mutations.create_inline_retry_command(
            operation="task_center_team_retry",
            request_key_hash=uuid.uuid4().hex,
            payload_hash="payload",
            input_targets=[7],
            targets=[7],
            parameters={},
            chunk_size=1,
            duplicate_count=0,
        )
        self.assertFalse(reused)
        first = {"key": 7, "status": "updated", "detail": {"kept": [1, None]}}
        with mapped_operations() as mapped, query_count() as queries:
            bulk_mutations.save_inline_task_retry_item(command["id"], 0, first)
            bulk_mutations.save_inline_task_retry_item(command["id"], 0, {"key": 7, "status": "failed"})
        self.assertEqual(queries.count, 4)
        self.assertIn("operation_bulk_mutation_receipts", mapped["write"])
        self.assertEqual(bulk_mutations.inline_task_retry_items(command["id"]), {7: first})
        result = {"items": [first], "updated_count": 1, "failed_count": 0}
        with mapped_operations() as mapped, query_count() as queries:
            self.assertEqual(bulk_mutations.finish_inline_task_retry(command["id"], result), result)
        self.assertEqual(queries.count, 3)
        self.assertIn("operation_bulk_mutation_commands", mapped["write"])
        self.assertEqual(bulk_mutations.get_command_result(command["id"]), result)

    def test_renewal_updates_only_the_current_owner_and_fence(self):
        selected = self.selection()
        self.assertFalse(bulk.renew_work("selection", selected["id"], None, 0))
        unclaimed = orm_bulk_support.raw_selection(selected["id"])
        self.assertIsNone(unclaimed["owner_id"])
        self.assertIsNone(unclaimed["lease_until"])
        self.assertEqual(unclaimed["fence"], 0)
        lease = bulk.claim_work("selection", "current-owner")[0]
        self.assertEqual(lease["id"], selected["id"])
        with mapped_operations() as mapped, query_count() as queries:
            self.assertTrue(bulk.renew_work("selection", selected["id"], "current-owner", lease["fence"]))
            self.assertFalse(bulk.renew_work("selection", selected["id"], "stale-owner", lease["fence"]))
        self.assertEqual(queries.count, 2)
        self.assertIn("operation_selections", mapped["write"])
