# -*- coding: utf-8 -*-
"""行级仓储的快照冲突与初始化回归。"""
from __future__ import annotations

import unittest
from core import db
from core.storage import records as rs
from core.storage.db_legacy import SnapshotConflictError
from tests.support_pg import PostgresTestCase


class FreshSchemaCreateTests(PostgresTestCase):
    """首次业务调用也必须自己完成行级表初始化。"""

    def test_create_job_and_account_initialize_a_new_schema(self):
        # 本类没有 setUp 调 rs.init()；PostgresTestCase 只创建 schema，不创建业务表。
        job = db.create_job("outlook", data={"config_snapshot": {"plan_check_enabled": False}})
        account_id = db.insert_account(
            email="fresh-schema@example.test",
            access_token="token-fresh-schema",
        )

        self.assertIsNotNone(rs.get_row(rs.JOBS, job["id"]))
        self.assertIsNotNone(rs.get_row(rs.ACCOUNTS, account_id))


class FreshSchemaAccountTests(PostgresTestCase):
    """账号入口单独验证：不能依赖 create_job 先建过业务表。"""

    def test_insert_account_initializes_a_new_schema(self):
        account_id = db.insert_account(
            email="fresh-account-schema@example.test",
            access_token="token-fresh-account-schema",
        )

        self.assertIsNotNone(rs.get_row(rs.ACCOUNTS, account_id))


class SnapshotConflictTests(PostgresTestCase):
    def setUp(self):
        rs.reset_ready()
        rs.init()

    def test_versioned_stale_snapshot_raises_and_does_not_report_success(self):
        job_id = rs.insert_row(rs.JOBS, {"job_uuid": "snapshot-versioned", "status": "queued"})
        stale = rs.get_row(rs.JOBS, job_id, include_version=True)
        rs.patch_row(rs.JOBS, job_id, {"status": "running"})

        with self.assertRaises(SnapshotConflictError):
            db._sync_table(rs.JOBS, [stale])

        self.assertEqual(rs.get_row(rs.JOBS, job_id)["status"], "running")

    def test_unversioned_existing_snapshot_is_rejected_instead_of_full_overwrite(self):
        job_id = rs.insert_row(rs.JOBS, {"job_uuid": "snapshot-unversioned", "status": "queued"})
        stale = rs.get_row(rs.JOBS, job_id)
        rs.patch_row(rs.JOBS, job_id, {"status": "running", "worker_pid": 123})

        with self.assertRaises(SnapshotConflictError):
            db._sync_table(rs.JOBS, [stale])

        row = rs.get_row(rs.JOBS, job_id)
        self.assertEqual(row["status"], "running")
        self.assertEqual(row["worker_pid"], 123)

    def test_compat_snapshot_insert_does_not_delete_unmentioned_rows(self):
        first_id = rs.insert_row(rs.JOBS, {"job_uuid": "kept-1", "status": "success"})
        second_id = rs.insert_row(rs.JOBS, {"job_uuid": "kept-2", "status": "failed"})

        payload = {"job_uuid": "compat-new", "status": "queued"}
        db._sync_table(rs.JOBS, [payload])

        self.assertIsNotNone(rs.get_row(rs.JOBS, first_id))
        self.assertIsNotNone(rs.get_row(rs.JOBS, second_id))
        self.assertEqual(rs.count_rows(rs.JOBS), 3)

    def test_nested_data_filters_reserved_and_promoted_keys(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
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
        })

        row = rs.get_row(rs.ACCOUNTS, account_id)
        self.assertEqual(row["email"], "nested-data@example.test")
        self.assertEqual(row["plan_check_status"], "success")
        self.assertEqual(row["keep_nested_value"], {"kind": "business"})
        self.assertNotIn("deactivated", row)
        self.assertNotIn("account_has_access_token", row)
        self.assertNotIn("copy_line", row)
        self.assertNotIn("account_copy_line", row)
        self.assertNotIn("__record_version", row)

        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT data FROM {rs._qualified(rs.ACCOUNTS)} WHERE id = %s",
                (account_id,),
            )
            data = cur.fetchone()["data"]
        self.assertEqual(data, {"keep_nested_value": {"kind": "business"}})

    def test_nested_data_survives_partial_patch_with_shallow_jsonb_merge(self):
        job_id = rs.insert_row(rs.JOBS, {
            "job_uuid": "nested-data-patch",
            "status": "queued",
            "data": {
                "config_snapshot": {"plan_check_enabled": True},
                "opaque_payload": {"version": 1},
            },
        })

        rs.patch_row(rs.JOBS, job_id, {
            "status": "running",
            "data": {
                "opaque_payload": {"version": 2},
                "status": "nested-status-must-not-win",
                "copy_line": "derived-metadata",
            },
        })

        row = rs.get_row(rs.JOBS, job_id)
        self.assertEqual(row["status"], "running")
        self.assertEqual(row["config_snapshot"], {"plan_check_enabled": True})
        self.assertEqual(row["opaque_payload"], {"version": 2})
        self.assertNotIn("copy_line", row)
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT data FROM {rs._qualified(rs.JOBS)} WHERE id = %s",
                (job_id,),
            )
            self.assertEqual(cur.fetchone()["data"], {
                "config_snapshot": {"plan_check_enabled": True},
                "opaque_payload": {"version": 2},
            })




if __name__ == "__main__":
    unittest.main()
