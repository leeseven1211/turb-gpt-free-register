"""真实许可准入、容量和精确代际更新均使用映射实体。"""

from tests.storage_support import orm_domain_scenarios as probes
from core.storage.operations import permits
from tests.storage_support.orm_rows import mapped_operations
from tests.support_pg import PostgresTestCase


class ExecutionPermitOrmTests(PostgresTestCase):
    def setUp(self):
        probes.ensure_permit_tables()

    def test_atomic_capacity_and_generation_fenced_writes_are_mapped(self):
        with mapped_operations() as observed:
            first = probes.admit_single("synthetic-first", "generation-one")
            self.assertEqual(first["blocked_by"], [])
            second = probes.admit_single("synthetic-second", "generation-two")
            self.assertEqual(second["blocked_by"], ["global_capacity"])
            self.assertFalse(permits.heartbeat(first["permit_id"], "stale-generation"))
            self.assertTrue(permits.heartbeat(first["permit_id"], "generation-one", state="running", thread_id=123))
            self.assertFalse(permits.release(first["permit_id"], "stale-generation"))
            self.assertTrue(permits.release(first["permit_id"], "generation-one"))
            self.assertFalse(permits.validate(first["permit_id"], "generation-one"))
        for table in (
            "operation_execution_permits",
            "operation_execution_permit_scopes",
            "operation_execution_requests",
            "operation_execution_dispatch_cursor",
        ):
            self.assertIn(table, observed["write"])

    def test_waiting_collection_uses_one_current_capacity_and_keeps_identities(self):
        requests = [
            {"execution_key": f"synthetic-{index}", "task_type": "synthetic", "batch_key": ""} for index in range(5)
        ]
        with mapped_operations() as observed:
            first = probes.observe_waiting_requests(requests)
            second = probes.observe_waiting_requests(requests)
        self.assertEqual(first, second)
        self.assertEqual(first, [{"blocked_by": ["executor_capacity"]}] * len(requests))
        self.assertEqual(observed["write"].count("operation_execution_requests"), 1)
