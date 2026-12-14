# -*- coding: utf-8 -*-
"""行级仓储的快照冲突与初始化回归。"""

from __future__ import annotations

import unittest
from core import db
from core.storage import records as rs
from core.storage.db_legacy import SnapshotConflictError
from tests.support_pg import PostgresTestCase
from tests.storage_support import storage_regression_hooks as hooks
from tests.storage_support import record_fixtures
from tests.storage_support import storage_snapshot_safety_scenario
from tests.storage_support import record_reads
from tests.storage_support import storage_snapshot_safety_row_facts1


class FreshSchemaCreateTests(PostgresTestCase):
    """首次业务调用也必须自己完成行级表初始化。"""

    def test_create_job_and_account_initialize_a_new_schema(self):
        # 本类没有 setUp 调 rs.init()；PostgresTestCase 只创建 schema，不创建业务表。
        job = db.create_job("outlook", data={"config_snapshot": {"plan_check_enabled": False}})
        account_id = db.insert_account(
            email="fresh-schema@example.test",
            access_token="token-fresh-schema",
        )

        self.assertIsNotNone(record_fixtures.snapshot_registration_job(job["id"]))
        self.assertIsNotNone(record_fixtures.snapshot_account(account_id))


class FreshSchemaAccountTests(PostgresTestCase):
    """账号入口单独验证：不能依赖 create_job 先建过业务表。"""

    def test_insert_account_initializes_a_new_schema(self):
        account_id = db.insert_account(
            email="fresh-account-schema@example.test",
            access_token="token-fresh-account-schema",
        )

        self.assertIsNotNone(record_fixtures.snapshot_account(account_id))


class SnapshotConflictTests(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        storage_snapshot_safety_row_facts1.setUp_init_1()

    def test_versioned_stale_snapshot_raises_and_does_not_report_success(self):
        job_id = record_fixtures.create_registration_job({"job_uuid": "snapshot-versioned", "status": "queued"})
        stale = record_fixtures.snapshot_registration_job(job_id, include_version=True)
        record_fixtures.update_registration_job(job_id, {"status": "running"})

        with self.assertRaises(SnapshotConflictError):
            hooks.apply_registration_job_snapshots([stale])

        self.assertEqual(record_fixtures.snapshot_registration_job(job_id)["status"], "running")

    def test_unversioned_existing_snapshot_is_rejected_instead_of_full_overwrite(self):
        job_id = record_fixtures.create_registration_job({"job_uuid": "snapshot-unversioned", "status": "queued"})
        stale = record_fixtures.snapshot_registration_job(job_id)
        record_fixtures.update_registration_job(job_id, {"status": "running", "worker_pid": 123})

        with self.assertRaises(SnapshotConflictError):
            hooks.apply_registration_job_snapshots([stale])

        row = record_fixtures.snapshot_registration_job(job_id)
        self.assertEqual(row["status"], "running")
        self.assertEqual(row["worker_pid"], 123)

    def test_compat_snapshot_insert_does_not_delete_unmentioned_rows(self):
        first_id = record_fixtures.create_registration_job({"job_uuid": "kept-1", "status": "success"})
        second_id = record_fixtures.create_registration_job({"job_uuid": "kept-2", "status": "failed"})

        payload = {"job_uuid": "compat-new", "status": "queued"}
        hooks.apply_registration_job_snapshots([payload])

        self.assertIsNotNone(record_fixtures.snapshot_registration_job(first_id))
        self.assertIsNotNone(record_fixtures.snapshot_registration_job(second_id))
        self.assertEqual(record_reads.count_registration_jobs(), 3)

    def test_nested_data_filters_reserved_and_promoted_keys(self):
        account_id = record_fixtures.create_account(
            {
                "email": "nested-data@example.test",
                "plan_check_status": "success",
                "data": {
                    "email": "nested-email-must-not-win",
                    "plan_check_status": "nested-status-must-not-win",
                    "deactivated": True,
                    "account_has_access_token": True,
                    "copy_line": "derived-metadata",
                    "account_copy_line": "derived-account-metadata",
                    "__record_version": "stale-version",
                    "keep_nested_value": {"kind": "business"},
                },
            }
        )

        row = record_fixtures.snapshot_account(account_id)
        self.assertEqual(row["email"], "nested-data@example.test")
        self.assertEqual(row["plan_check_status"], "success")
        self.assertEqual(row["keep_nested_value"], {"kind": "business"})
        self.assertNotIn("deactivated", row)
        self.assertNotIn("account_has_access_token", row)
        self.assertNotIn("copy_line", row)
        self.assertNotIn("account_copy_line", row)
        self.assertNotIn("__record_version", row)

        data = storage_snapshot_safety_scenario.nested_data_filters_reserved_and_promoted_keys_database_11(account_id)
        self.assertEqual(data, {"keep_nested_value": {"kind": "business"}})

    def test_nested_data_survives_partial_patch_with_shallow_jsonb_merge(self):
        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "nested-data-patch",
                "status": "queued",
                "data": {
                    "config_snapshot": {"plan_check_enabled": True},
                    "opaque_payload": {"version": 1},
                },
            }
        )

        record_fixtures.update_registration_job(
            job_id,
            {
                "status": "running",
                "data": {
                    "opaque_payload": {"version": 2},
                    "status": "nested-status-must-not-win",
                    "copy_line": "derived-metadata",
                },
            },
        )

        row = record_fixtures.snapshot_registration_job(job_id)
        self.assertEqual(row["status"], "running")
        self.assertEqual(row["config_snapshot"], {"plan_check_enabled": True})
        self.assertEqual(row["opaque_payload"], {"version": 2})
        self.assertNotIn("copy_line", row)
        observed_1 = (
            storage_snapshot_safety_scenario.nested_data_survives_partial_patch_with_shallow_jsonb_merge_database_8(
                job_id
            )
        )
        self.assertEqual(
            observed_1, {"config_snapshot": {"plan_check_enabled": True}, "opaque_payload": {"version": 2}}
        )


if __name__ == "__main__":
    unittest.main()
