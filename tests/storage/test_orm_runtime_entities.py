"""运行时实体走真实 ORM，复核 SQL 次数、fencing 与外层回滚。"""

import os
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import postgres, runtime_config, runtime_workers, scheduler_state
from tests.storage_support import orm_domain_scenarios as probes
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.storage_support.orm_runtime import assert_worker_autocommit_cas, rollback_worker_generation, warm_runtime
from tests.support_pg import PostgresTestCase


class RuntimeEntitiesOrmTests(PostgresTestCase):
    def setUp(self):
        self.environment = patch.dict(
            os.environ,
            {
                "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
            },
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        warm_runtime()

    def test_worker_generation_fencing_and_projection_use_mapped_statements(self):
        identity = {
            "host": "test-host",
            "pid": 123,
            "process_start": "synthetic-start",
            "mode": "worker",
            "release": "synthetic-sha",
        }
        with mapped_operations() as observed, query_count() as queries:
            first = runtime_workers.begin_generation("synthetic-worker", "nonce-a", identity)
            repeated = runtime_workers.begin_generation("synthetic-worker", "nonce-a", identity)
            replacement = runtime_workers.begin_generation("synthetic-worker", "nonce-b", identity)
            self.assertFalse(runtime_workers.heartbeat(first, {"state": "running", "ready": True}))
            self.assertTrue(runtime_workers.heartbeat(replacement, {"state": "running", "ready": True}))
            result = runtime_workers.read_worker("synthetic-worker")
        self.assertEqual((first.generation, repeated.generation, replacement.generation), (1, 1, 2))
        self.assertTrue(result["ready"])
        self.assertEqual(result["generation"], 2)
        self.assertEqual(queries.count, 7)
        self.assertEqual(observed["write"], ["runtime_workers"] * 5)
        self.assertEqual(observed["select"], ["runtime_workers"])

    def test_worker_write_rolls_back_with_callers_transaction(self):
        rollback_worker_generation(self)

    def test_worker_single_statement_autocommit_cas_keeps_generation_fence(self):
        assert_worker_autocommit_cas(self)

    def test_configuration_bulk_and_snapshot_use_mapped_entities(self):
        with mapped_operations() as observed:
            self.assertEqual(runtime_config.write_values({"A": "one", "B": "two"}, activate=True), ["A", "B"])
            self.assertEqual(runtime_config.read_snapshot(keys=["B"]), ({"B": "two"}, 1))
            self.assertEqual(runtime_config.read_snapshot(keys=[]), ({}, 1))
            self.assertEqual(runtime_config.write_values({"A": "one"}), [])
            self.assertEqual(runtime_config.write_values({"A": "three"}), ["A"])
            self.assertEqual(runtime_config.read_snapshot(), ({"A": "three", "B": "two"}, 2))
        self.assertIn("runtime_config_history", observed["write"])
        self.assertIn("runtime_config_values", observed["write"])
        self.assertIn("runtime_config_meta", observed["write"])
        self.assertIn("runtime_config_meta", observed["select"])

    def test_scheduler_preserves_other_entries_and_uses_collection_mapping(self):
        with mapped_operations() as observed:
            scheduler_state.mark_ran("alpha")
            scheduler_state.mark_ran("beta")
            scheduler_state.mark_ran("alpha")
            scheduler_state.reset("beta")
            self.assertIsNotNone(scheduler_state.last_run_at("alpha"))
            self.assertIsNone(scheduler_state.last_run_at("beta"))
        self.assertTrue(observed["write"])
        self.assertEqual(set(observed["write"]), {"app_collections"})
        self.assertEqual(set(observed["select"]), {"app_collections"})

    def test_collection_round_trip_json_null_and_nested_payload(self):
        with mapped_operations() as observed:
            probes.write_collection_fixture()
            postgres.reset_cache()
            self.assertEqual(probes.read_null_collection(), (True, None))
            self.assertEqual(probes.read_data_collection(), (True, {"中文": [None, False, 1]}))
        self.assertEqual(observed["write"], ["app_collections", "app_collections"])
        self.assertEqual(observed["select"], ["app_collections", "app_collections"])
