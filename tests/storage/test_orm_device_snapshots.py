"""设备快照试点的查询次数、旧表和跨 schema 行为。"""

import os
from unittest.mock import patch

from psycopg import errors

from tests.storage import test_device_snapshots as fixtures
from tests.support_pg import PostgresTestCase, drop_schema, temporary_schema_name
from tests.storage_support import snapshot_orm_observations as mapped_observations
from tests.storage_support import storage_lock_probes as probes
from tests.storage_support import orm_device_snapshots_database_facts1
from tests.storage_support import orm_device_snapshots_transaction_facts1


class ORMDeviceSnapshotTests(PostgresTestCase):
    def setUp(self):
        fixtures.DeviceSnapshotStoreTests.setUp(self)
        self.store.init()
        # 冷启动方言探测单独验证，热路径 SQL 次数与旧实现一致。
        self.store.load_registration_snapshot(self.account_id, self.email)

    def test_read_and_write_query_counts_stay_constant(self):
        observed_1, observed_2, observed_3, observed_4, observed_5 = (
            orm_device_snapshots_transaction_facts1.read_and_write_query_counts_stay_constant_facts_1(
                self.account_id, self.email, self.snapshot
            )
        )
        self.assertEqual(3, observed_1)
        self.assertEqual(1, observed_2)
        self.assertEqual("device-fixture", observed_3)
        self.assertEqual(2, observed_4)
        self.assertFalse(observed_5)

    def test_existing_schema_maps_without_automatic_ddl(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        observed_1, observed_2 = (
            orm_device_snapshots_database_facts1.existing_schema_maps_without_automatic_ddl_facts_1(
                self.account_id, self.email
            )
        )
        self.assertEqual(1, observed_1)
        self.assertIsNotNone(observed_2)

    def test_schema_translation_does_not_reuse_another_tenants_rows(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        other = temporary_schema_name("orm_snapshot_other")
        probes.create_snapshot_tenant(other)
        try:
            with patch.dict(os.environ, TURB_DB_SCHEMA=other):
                observed_1 = probes.mapped_snapshot_identities()
                self.assertEqual([], observed_1)
            observed_1, observed_2 = (
                orm_device_snapshots_transaction_facts1.schema_translation_does_not_reuse_another_tenants_rows_facts_2()
            )
            self.assertEqual(1, observed_1)
            self.assertEqual(self.account_id, observed_2)
        finally:
            drop_schema(other)

    def test_new_evidence_is_flushed_as_a_mapped_entity(self):
        with mapped_observations.flushed_entities() as mapped:
            self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        self.assertEqual(["DeviceSnapshot"], mapped)

    def test_operation_and_metadata_reads_use_loaded_mapped_entities(self):
        snapshot = dict(self.snapshot, capture_kind="operation", operation="refresh_at")
        self.store.save_snapshot(self.account_id, self.email, snapshot)
        with mapped_observations.selected_entities() as mapped:
            loaded = self.store.load_latest_operation_snapshot(self.account_id, self.email)
            metadata = self.store.list_snapshot_metadata(self.account_id, self.email)
        self.assertEqual("refresh_at", loaded["operation"])
        self.assertEqual(1, len(metadata))
        self.assertEqual(["DeviceSnapshot", "DeviceSnapshot"], mapped)

    def test_account_lock_wait_uses_the_shared_deadline_and_rolls_back(self):
        with probes.snapshot_account_owner(self.account_id):
            with self.assertRaises((errors.QueryCanceled, errors.LockNotAvailable)):
                orm_device_snapshots_transaction_facts1.account_lock_wait_uses_the_shared_deadline_and_rolls_back_facts_3(
                    self.account_id, self.email, self.snapshot
                )
        self.assertIsNone(self.store.load_registration_snapshot(self.account_id, self.email))
        saved = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        self.assertTrue(saved["created"])
