"""退役功能启动、精准清理与提交后文件处理回归。"""

from __future__ import annotations

import json
import os
from pathlib import Path
from unittest.mock import patch

from psycopg.rows import dict_row

from core.storage import postgres
from tests.support_pg import PostgresTestCase
from tests.storage.retired_features_support import RetiredFeaturesFixture


class RetiredFeaturesTests(RetiredFeaturesFixture):
    def test_precise_cleanup_keeps_other_business_and_account_facts(self):
        self.apply()
        self.assertEqual(self.sql("SELECT id FROM operation_tasks"), [{"id": 2}])
        for table in ("operation_runs", "operation_diagnostic_revisions", "operation_diagnostic_manifests",
                      "operation_settlement_receipts", "operation_settlement_cleanup", "operation_events",
                      "account_operation_leases", "operation_resources"):
            self.assertEqual(len(self.sql(f"SELECT * FROM {table}")), 1, table)
        self.assertEqual(self.sql("SELECT permit_id FROM operation_execution_permits"), [{"permit_id": "keep"}])
        self.assertEqual(self.sql("SELECT key FROM runtime_config_values"), [{"key": "KEEP_KEY"}])
        self.assertEqual(self.sql("SELECT key FROM runtime_config_history"), [{"key": "KEEP_KEY"}])
        account = self.sql("SELECT * FROM registered_accounts")[0]
        self.assertEqual(account["access_token"], "keep-token")
        self.assertEqual(account["current_plan_type"], "plus")
        self.assertEqual(account["data"], {"team_id": 7, "plan_check_ok": True})
        self.assertNotIn("extract_link_status", account)
        self.assertEqual(self.sql("SELECT to_regclass(%s) AS table", (f"{self.schema}.extract_link_provider_jobs",)), [{"table": None}])
        self.assertTrue(self.retired_log.exists(), "数据库提交前后均须由独立文件清理入口处理")
        self.migration().drain_pending_logs()
        self.assertFalse(self.retired_log.exists())
        self.assertTrue(self.keep_log.exists())
        self.apply()
        self.migration().drain_pending_logs()

    def test_nonterminal_task_refuses_and_rolls_back_without_unlink(self):
        self.sql("UPDATE operation_runs SET status='running' WHERE id=11")
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        self.assertEqual(len(self.sql("SELECT * FROM operation_tasks")), 2)
        self.assertTrue(self.retired_log.exists())

    def test_failed_transaction_does_not_schedule_or_delete_files(self):
        with self.assertRaisesRegex(RuntimeError, "回滚"):
            with postgres.connect(row_factory=dict_row) as conn:
                self.migration().apply_retirement(conn)
                raise RuntimeError("回滚")
        self.assertTrue(self.retired_log.exists())
        self.assertEqual(len(self.sql("SELECT * FROM operation_tasks")), 2)
        self.migration().drain_pending_logs()
        self.assertTrue(self.retired_log.exists())

    def test_outside_root_rejected_before_database_deletion(self):
        outside = self.root.parent / (self.root.name + "-outside.jsonl")
        outside.write_text("越界日志", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        self.sql("UPDATE operation_runs SET log_file=%s WHERE id=11", (str(outside),))
        with self.assertRaisesRegex(ValueError, "retired_features_log_outside_roots"):
            self.apply()
        self.assertTrue(outside.exists())
        self.assertEqual(len(self.sql("SELECT * FROM operation_tasks")), 2)

    def test_file_failure_is_retryable_with_persistent_manifest(self):
        self.apply()
        with patch.object(Path, "unlink", side_effect=PermissionError("不可删除")):
            with self.assertRaisesRegex(RuntimeError, "retired_features_log_unlink_failed"):
                self.migration().drain_pending_logs()
        self.assertEqual(len(self.sql("SELECT * FROM retired_feature_log_cleanup")), 1)
        self.migration().drain_pending_logs()
        self.assertFalse(self.retired_log.exists())
        self.assertEqual(self.sql("SELECT * FROM retired_feature_log_cleanup"), [])

    def test_shared_log_reference_is_kept(self):
        self.sql("UPDATE operation_runs SET log_file=%s WHERE id=12", (str(self.retired_log),))
        self.apply()
        self.migration().drain_pending_logs()
        self.assertTrue(self.retired_log.exists(), "保留任务共用的日志必须保留")

    def test_generated_columns_are_physically_removed(self):
        self.sql("CREATE INDEX old_extract_index ON operation_runs(task_extract_dummy)")
        self.apply()
        columns = self.sql("SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name='operation_runs'",
                           (self.schema,))
        self.assertNotIn("task_extract_dummy", {row["column_name"] for row in columns})

    def test_bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode(self):
        bootstrap = self.root / "bootstrap.env"
        before = b"# keep\r\nKEEP='a'  # tail\r\n\r\nexport CLOAK_USER_DATA_DIR=\"old\r\nvalue\"\r\nOTHER=still\r\nEXTRACT_LINK_OLD='removed'\r\n"
        expected = b"# keep\r\nKEEP='a'  # tail\r\n\r\nOTHER=still\r\n"
        bootstrap.write_bytes(before)
        bootstrap.chmod(0o640)
        with patch.dict(os.environ, {"TURB_BOOTSTRAP_ENV_FILE": str(bootstrap)}):
            self.apply()
            self.assertEqual(bootstrap.read_bytes(), before)
            with patch("os.replace", side_effect=PermissionError("只读")):
                with self.assertRaisesRegex(RuntimeError, "retired_features_bootstrap_cleanup_failed"):
                    self.migration().drain_pending_files()
            self.assertEqual(bootstrap.read_bytes(), before)
            self.assertEqual(len(self.sql("SELECT * FROM retired_feature_bootstrap_cleanup")), 1)
            self.migration().drain_pending_files()
            self.assertEqual(bootstrap.read_bytes(), expected)
            self.assertEqual(bootstrap.stat().st_mode & 0o777, 0o640)
            self.assertEqual(self.sql("SELECT * FROM retired_feature_bootstrap_cleanup"), [])

    def test_legacy_account_collection_and_worker_components_are_precise(self):
        self.sql("""
            CREATE TABLE runtime_workers(id TEXT PRIMARY KEY,status JSONB);
            INSERT INTO runtime_workers VALUES ('keep-worker','{"components":{"extract_executor":{"alive":false},"registration_executor":{"alive":true}},"worker_pid":42}');
            INSERT INTO app_collections(name,payload) VALUES
                ('注册成功的邮箱.json','[{"email":"kept@example.invalid","extract_link_url":"old","password":"keep","data":{"extract_link_ok":true,"team_id":7}}]'),
                ('unrelated','[{"extract_link_url":"must-keep"}]');
        """)
        self.apply()
        payload = self.sql("SELECT payload FROM app_collections WHERE name='注册成功的邮箱.json'")[0]["payload"]
        self.assertEqual(payload, [{"email": "kept@example.invalid", "password": "keep", "data": {"team_id": 7}}])
        self.assertEqual(self.sql("SELECT payload FROM app_collections WHERE name='unrelated'")[0]["payload"],
                         [{"extract_link_url": "must-keep"}])
        self.assertEqual(self.sql("SELECT status FROM runtime_workers")[0]["status"],
                         {"components": {"registration_executor": {"alive": True}}, "worker_pid": 42})

    def test_hundred_log_candidates_preserve_shared_paths_with_fixed_query_count(self):
        from psycopg import Cursor
        self.sql("""
            CREATE TABLE IF NOT EXISTS account_action_tasks(id BIGINT PRIMARY KEY,task_uuid TEXT,task_type TEXT,
                status TEXT,batch_id TEXT,log_file TEXT);
        """)
        normalized_directory = self.root / "normalize"
        normalized_directory.mkdir()
        canonical_shared = self.root / "canonical-shared.jsonl"
        raw_shared = self.root / "raw-shared.jsonl"
        canonical_shared.write_text("保留规范路径引用", encoding="utf-8")
        raw_shared.write_text("保留原始路径引用", encoding="utf-8")
        raw_canonical_alias = str(normalized_directory / ".." / canonical_shared.name)
        self.sql("UPDATE operation_runs SET log_file=%s WHERE id=12", (str(canonical_shared.resolve()),))
        self.sql("INSERT INTO account_action_tasks(id,task_uuid,task_type,status,log_file) "
                 "VALUES(31,'keep-legacy-log','check_plan','success',%s)", (str(raw_shared),))
        self.sql("UPDATE operation_runs SET log_file='' WHERE id=11")
        counts = []
        class DiscardProbe(Exception):
            pass
        for count in (3, 100):
            rows = []
            for index in range(count):
                path = raw_canonical_alias if index == 0 else str(raw_shared) if index == 1 else str(self.root / f"candidate-{index}.jsonl")
                rows.append({"id": 1000 + index, "run_uuid": f"candidate-{index}", "log_file": path})
            self.sql("DELETE FROM operation_runs WHERE id>=1000")
            self.sql("""INSERT INTO operation_runs(id,run_uuid,task_id,status,batch_id,log_file)
                SELECT r.id,r.run_uuid,1,'success',1,r.log_file FROM jsonb_to_recordset(%s::jsonb)
                r(id BIGINT,run_uuid TEXT,log_file TEXT)""", (json.dumps(rows),))
            statements = []
            original = Cursor.execute
            def measured(cursor, statement, parameters=None, **kwargs):
                statements.append(str(statement))
                return original(cursor, statement, parameters, **kwargs)
            with self.subTest(candidates=count), patch.object(Cursor, "execute", measured):
                try:
                    with postgres.connect(row_factory=dict_row) as conn:
                        self.migration().apply_retirement(conn)
                        with conn.cursor() as cur:
                            cur.execute(f'SELECT path FROM "{self.schema}".retired_feature_log_cleanup ORDER BY path')
                            queued = {row["path"] for row in cur.fetchall()}
                        self.assertEqual(queued, {str((self.root / f"candidate-{index}.jsonl").resolve()) for index in range(2,count)})
                        raise DiscardProbe()
                except DiscardProbe:
                    pass
            counts.append(len(statements))
            shared_queries = [statement for statement in statements if "log_file" in statement and "NOT (" in statement
                              and ("operation_runs" in statement or "account_action_tasks" in statement)]
            self.assertLessEqual(len(shared_queries), 2, "两个源表各查询一次共享引用")
        print(f"退役日志候选SQL：3个={counts[0]}条，100个={counts[1]}条；共享引用各源表最多1次")
        self.assertLessEqual(counts[1], counts[0] + 2, f"3个候选执行{counts[0]}条SQL，100个候选执行{counts[1]}条SQL")
        self.assertTrue(canonical_shared.exists())
        self.assertTrue(raw_shared.exists())


class RetiredFeaturesStartupTests(PostgresTestCase):
    def test_new_schema_and_already_migrated_schema_initialize_normally(self):
        from core.storage import records, retired_features
        from core.storage.operations import schema
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema}):
            records.reset_ready()
            records.init()
            with (
                patch.object(records, "_READY_KEY", ""),
                patch.object(retired_features, "apply_retirement", wraps=retired_features.apply_retirement) as retire,
            ):
                records.init()
                retire.assert_not_called()
            schema.reset_ready()
            schema.init_operation_schema()
            with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                cur.execute(f'SELECT version FROM "{self.schema}".record_store_schema_migrations ORDER BY version')
                self.assertEqual(
                    [row["version"] for row in cur.fetchall()],
                    list(range(1, records._SCHEMA_VERSION + 1)),
                )
                cur.execute("SELECT to_regclass(%s) AS name", (f"{self.schema}.extract_link_provider_jobs",))
                self.assertIsNone(cur.fetchone()["name"])
