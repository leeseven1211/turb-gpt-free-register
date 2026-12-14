from __future__ import annotations

from core.storage.operations import schema
from tests.support_pg import PostgresTestCase
from tests.storage_support.operations_shared_submission import submission_scope
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch


class SharedBulkSubmissionTests(PostgresTestCase):
    def test_create_specs_is_collection_idempotent_and_preserves_order(self):
        schema.reset_operation_ready()
        schema.init_operation_schema()
        with submission_scope() as work:
            first = work.create_specs([
                {
                    "task_type": "plan_check", "account_id": 7, "email": "a@example.test",
                    "source_id": "bulk-test:7", "trigger": "manual_bulk",
                    "resource_family": "openai_interactive", "data": {"timezone_offset_min": "-"},
                },
                {
                    "task_type": "live_check", "account_id": 8, "email": "b@example.test",
                    "source_id": "bulk-test:8", "trigger": "manual_bulk",
                    "resource_family": "openai_interactive", "data": {},
                },
            ])
        self.assertEqual([row["account_id"] for row in first], [7, 8])
        self.assertTrue(all(row["accepted"] and not row["reused"] for row in first))
        with submission_scope() as work:
            self.assertEqual(work.original_source_counts(), (2, 2))
            second = work.create_specs([
                {
                    "task_type": "plan_check", "account_id": 7, "email": "a@example.test",
                    "source_id": "bulk-test:7", "trigger": "manual_bulk",
                    "resource_family": "openai_interactive", "data": {"timezone_offset_min": "-"},
                },
                {
                    "task_type": "live_check", "account_id": 8, "email": "b@example.test",
                    "source_id": "bulk-test:8", "trigger": "manual_bulk",
                    "resource_family": "openai_interactive", "data": {},
                },
            ])
        self.assertEqual([row["task_id"] for row in second], [row["task_id"] for row in first])
        self.assertTrue(all(row["reused"] for row in second))

    def test_conflicting_identity_duplicate_specs_and_concurrent_source_are_explicit(self):
        schema.reset_operation_ready()
        schema.init_operation_schema()
        spec = {"task_type": "plan_check", "account_id": 7, "email": "a@example.test",
                "source_id": "idempotent-shared", "data": {"mode": "a"}}
        with submission_scope() as work:
            result = work.create_specs([spec, spec])
        self.assertEqual(result[0]["task_id"], result[1]["task_id"])
        for changed in (
            {"account_id": 8}, {"task_type": "live_check"}, {"data": {"mode": "b"}},
            {"resource_family": "completion_coordinator"}, {"email": "changed@example.test"},
        ):
            with self.subTest(changed=changed), self.assertRaisesRegex(ValueError, "idempotency_key_conflict"):
                with submission_scope() as work:
                    work.create_specs([{**spec, **changed}])
        concurrent = {**spec, "source_id": "concurrent-shared", "account_id": None}
        def create():
            with submission_scope() as work:
                return work.create_specs([concurrent])[0]
        with ThreadPoolExecutor(max_workers=2) as pool:
            values = list(pool.map(lambda _: create(), range(2)))
        self.assertEqual(values[0]["task_id"], values[1]["task_id"])
        self.assertEqual(sorted(item["reused"] for item in values), [False, True])

    def test_worker_runtime_data_does_not_change_submission_fingerprint(self):
        schema.reset_operation_ready()
        schema.init_operation_schema()
        spec = {"task_type": "plan_check", "account_id": 7, "email": "a@example.test",
                "source_id": "immutable-submission", "data": {"mode": "a"}}
        with submission_scope() as work:
            first = work.create_specs([spec])[0]
            work.write_runtime_only_data(first)
        with submission_scope() as work:
            replay = work.create_specs([spec])[0]
        self.assertTrue(replay["reused"])
        self.assertEqual(replay["task_id"], first["task_id"])
        self.assertEqual(replay["email"], "a@example.test")

    def test_configuration_requires_explicit_allowlist_and_rollback_is_shared(self):
        schema.reset_operation_ready()
        schema.init_operation_schema()
        spec = {"task_type": "live_check", "account_id": None, "source_id": "allowlist"}
        with self.assertRaisesRegex(ValueError, "requires_allowlist"):
            with submission_scope() as work:
                work.create_specs([{**spec, "data": {"config_snapshot": {"unlisted": 1}}}])
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with submission_scope() as work:
                work.create_specs([{
                    **spec, "config_snapshot": {"allowed": 1, "unlisted": 2}, "config_allowlist": ("allowed",),
                }])
                raise RuntimeError("rollback")
        with submission_scope() as work:
            self.assertEqual(work.allowlist_source_count(), 0)

    def test_shared_primitive_does_not_initialize_schema_inside_locked_transaction(self):
        schema.reset_operation_ready()
        schema.init_operation_schema()
        with patch.object(schema, "init_operation_schema", side_effect=AssertionError("nested initialization")):
            with submission_scope() as work:
                result = work.create_specs([{
                    "task_type": "live_check", "account_id": None, "source_id": "no-cold-init",
                }])
        self.assertTrue(result[0]["accepted"])
