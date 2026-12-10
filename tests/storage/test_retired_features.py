"""退役模块的精准清理与提交后日志删除回归。"""
from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from psycopg.rows import dict_row
from core.storage import postgres
from tests.support_pg import PostgresTestCase


class RetiredFeaturesTests(PostgresTestCase):
    def migration(self):
        try:
            return importlib.import_module("core.storage.retired_features")
        except ImportError:
            self.fail("缺少已授权退役模块的精准清理迁移")

    def sql(self, statement, parameters=()):
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f'SET LOCAL search_path TO "{self.schema}"')
            cur.execute(statement, parameters)
            return cur.fetchall() if cur.description else []

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"TASK_RUN_LOG_ROOT": str(self.root), "TURB_LEGACY_LOG_ROOTS": "[]",
                               "OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema}).start()
        self.sql("""
        CREATE TABLE IF NOT EXISTS registered_accounts(id BIGINT PRIMARY KEY, email TEXT, access_token TEXT,
            current_plan_type TEXT, extract_link_status TEXT, data JSONB);
        CREATE TABLE IF NOT EXISTS operation_batches(id BIGINT PRIMARY KEY, batch_type TEXT, status TEXT);
        CREATE TABLE IF NOT EXISTS operation_tasks(id BIGINT PRIMARY KEY, task_uuid TEXT, task_type TEXT,
            status TEXT, source_system TEXT, source_id TEXT, batch_id BIGINT REFERENCES operation_batches,
            parent_task_id BIGINT REFERENCES operation_tasks, root_task_id BIGINT REFERENCES operation_tasks);
        CREATE TABLE IF NOT EXISTS operation_runs(id BIGINT PRIMARY KEY, run_uuid TEXT, task_id BIGINT REFERENCES operation_tasks,
            status TEXT, batch_id BIGINT REFERENCES operation_batches, log_file TEXT,
            task_extract_dummy TEXT GENERATED ALWAYS AS ('old'::text) STORED);
        CREATE TABLE IF NOT EXISTS operation_diagnostic_revisions(id BIGINT PRIMARY KEY,
            run_id BIGINT REFERENCES operation_runs ON DELETE SET NULL, run_uuid TEXT, task_uuid TEXT);
        CREATE TABLE IF NOT EXISTS operation_diagnostic_manifests(id BIGINT PRIMARY KEY,
            task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL, task_uuid TEXT);
        CREATE TABLE IF NOT EXISTS operation_settlement_receipts(id BIGINT PRIMARY KEY, task_id BIGINT, run_id BIGINT, run_uuid TEXT);
        CREATE TABLE IF NOT EXISTS operation_settlement_cleanup(id BIGINT PRIMARY KEY,
            receipt_id BIGINT REFERENCES operation_settlement_receipts, run_id BIGINT);
        CREATE TABLE IF NOT EXISTS operation_events(id BIGINT PRIMARY KEY, task_id BIGINT REFERENCES operation_tasks,
            run_id BIGINT REFERENCES operation_runs);
        CREATE TABLE IF NOT EXISTS account_operation_leases(id BIGINT PRIMARY KEY, run_id BIGINT REFERENCES operation_runs);
        CREATE TABLE IF NOT EXISTS operation_resources(id BIGINT PRIMARY KEY, run_id BIGINT REFERENCES operation_runs);
        CREATE TABLE IF NOT EXISTS operation_execution_permits(permit_id TEXT PRIMARY KEY, run_id BIGINT,
            task_type TEXT, execution_key TEXT, released_at TIMESTAMPTZ, metadata JSONB DEFAULT '{}');
        CREATE TABLE IF NOT EXISTS operation_execution_permit_scopes(permit_id TEXT REFERENCES operation_execution_permits);
        CREATE TABLE IF NOT EXISTS operation_execution_requests(execution_key TEXT PRIMARY KEY, task_type TEXT);
        CREATE TABLE IF NOT EXISTS extract_link_provider_jobs(run_id BIGINT REFERENCES operation_runs);
        CREATE TABLE IF NOT EXISTS extract_link_payment_orders(task_id BIGINT REFERENCES operation_tasks);
        CREATE TABLE IF NOT EXISTS runtime_config_values(key TEXT PRIMARY KEY, value_encrypted TEXT);
        CREATE TABLE IF NOT EXISTS runtime_config_history(key TEXT, old_value_encrypted TEXT, new_value_encrypted TEXT);
        ALTER TABLE registered_accounts ADD COLUMN IF NOT EXISTS extract_link_status TEXT;
        ALTER TABLE operation_runs ADD COLUMN IF NOT EXISTS task_extract_dummy TEXT GENERATED ALWAYS AS ('old'::text) STORED;
        """)
        self.retired_log = self.root / "retired.jsonl"
        self.keep_log = self.root / "keep.jsonl"
        self.retired_log.write_text("待删日志", encoding="utf-8")
        self.keep_log.write_text("保留日志", encoding="utf-8")
        self.sql("""INSERT INTO operation_batches VALUES (1,'extract_link','success'),(2,'c2a','success');
            INSERT INTO operation_tasks VALUES
            (1,'old-task','extract_link','success','native','old',1,NULL,NULL),
            (2,'keep-task','c2a_auto_inspection','success','native','keep',2,NULL,NULL);
            INSERT INTO operation_runs(id,run_uuid,task_id,status,batch_id,log_file) VALUES
            (11,'old-run',1,'success',1,''),(12,'keep-run',2,'success',2,'');
            INSERT INTO operation_diagnostic_revisions VALUES (1,NULL,'old-run','old-task'),(2,12,'keep-run','keep-task');
            INSERT INTO operation_diagnostic_manifests VALUES (1,NULL,'old-task'),(2,2,'keep-task');
            INSERT INTO operation_settlement_receipts VALUES (1,1,11,'old-run'),(2,2,12,'keep-run');
            INSERT INTO operation_settlement_cleanup VALUES (1,1,11),(2,2,12);
            INSERT INTO operation_events VALUES (1,1,11),(2,2,12);
            INSERT INTO account_operation_leases VALUES (1,11),(2,12);
            INSERT INTO operation_resources VALUES (1,11),(2,12);
            INSERT INTO operation_execution_permits(permit_id,run_id,task_type,execution_key,released_at) VALUES
                ('old',11,'extract_link','operation_run:11',now()),('keep',12,'c2a_auto_inspection','operation_run:12',now());
            INSERT INTO operation_execution_permit_scopes VALUES ('old'),('keep');
            INSERT INTO operation_execution_requests VALUES ('operation_run:11','extract_link'),('operation_run:12','c2a_auto_inspection');
            INSERT INTO registered_accounts(id,email,access_token,current_plan_type,extract_link_status,data) VALUES (1,'kept@example.invalid','keep-token','plus','success',
                '{"extract_link_url":"old","extract_link_ok":true,"team_id":7,"plan_check_ok":true}'::jsonb);
            INSERT INTO runtime_config_values VALUES ('EXTRACT_LINK_UNKNOWN_OLD','old'),('BROWSER_USE_OLD','old'),('KEEP_KEY','keep');
            INSERT INTO runtime_config_history VALUES ('ACCOUNT_INSPECTION_OLD','old','old'),('SKYVERN_OLD','old','old'),('CLOAK_OLD','old','old'),('KEEP_KEY','keep','keep');
            """)
        self.sql("UPDATE operation_runs SET log_file=%s WHERE id=11", (str(self.retired_log),))
        self.sql("UPDATE operation_runs SET log_file=%s WHERE id=12", (str(self.keep_log),))

    def apply(self):
        with postgres.connect(row_factory=dict_row) as conn:
            self.migration().apply_retirement(conn)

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

    def test_bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise(self):
        self.sql("""
            CREATE TABLE operation_selections(id BIGINT PRIMARY KEY,action_key TEXT,
                consumed_by_batch_id BIGINT REFERENCES operation_batches,basis_batch_id BIGINT REFERENCES operation_batches,
                consumed_by_round_id BIGINT);
            CREATE TABLE operation_batch_controls(batch_id BIGINT PRIMARY KEY REFERENCES operation_batches,
                selection_id BIGINT REFERENCES operation_selections,initial_round_id BIGINT);
            CREATE TABLE operation_batch_rounds(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                member_selection_id BIGINT REFERENCES operation_selections,control_command_id BIGINT);
            CREATE TABLE operation_selection_targets(id BIGINT PRIMARY KEY,selection_id BIGINT REFERENCES operation_selections,
                canonical_target_id BIGINT REFERENCES operation_selection_targets,latest_requested_round_id BIGINT,
                source_target_round_id BIGINT);
            CREATE TABLE operation_batch_target_rounds(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                round_id BIGINT REFERENCES operation_batch_rounds,member_target_id BIGINT REFERENCES operation_selection_targets,
                canonical_target_id BIGINT REFERENCES operation_selection_targets,retry_from_target_round_id BIGINT REFERENCES operation_batch_target_rounds);
            CREATE TABLE operation_batch_run_links(id BIGINT PRIMARY KEY,target_round_id BIGINT REFERENCES operation_batch_target_rounds,
                task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,run_id BIGINT REFERENCES operation_runs ON DELETE SET NULL,
                task_id_snapshot BIGINT,run_id_snapshot BIGINT);
            CREATE TABLE operation_projection_outbox(id BIGINT PRIMARY KEY,target_round_id BIGINT REFERENCES operation_batch_target_rounds,
                task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,task_id_snapshot BIGINT);
            CREATE TABLE operation_batch_control_commands(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                scope_round_id BIGINT REFERENCES operation_batch_rounds);
            ALTER TABLE operation_batch_controls ADD FOREIGN KEY(initial_round_id) REFERENCES operation_batch_rounds DEFERRABLE INITIALLY DEFERRED;
            ALTER TABLE operation_batch_rounds ADD FOREIGN KEY(control_command_id) REFERENCES operation_batch_control_commands DEFERRABLE INITIALLY DEFERRED;
            CREATE TABLE operation_task_dependencies(id BIGINT PRIMARY KEY,parent_source_system TEXT,parent_source_id TEXT,
                child_source_system TEXT,child_source_id TEXT);
            CREATE TABLE account_action_batches(id TEXT PRIMARY KEY,action_type TEXT);
            CREATE TABLE account_action_tasks(id BIGINT PRIMARY KEY,task_uuid TEXT,task_type TEXT,status TEXT,
                batch_id TEXT REFERENCES account_action_batches,log_file TEXT);
            CREATE TABLE account_action_events(id BIGINT PRIMARY KEY,task_id BIGINT REFERENCES account_action_tasks);
            INSERT INTO operation_selections VALUES (101,'extract_link',1,NULL,NULL),(102,'c2a',2,NULL,NULL),(103,'account_inspection',NULL,NULL,NULL);
            INSERT INTO operation_batch_controls VALUES (1,101,NULL),(2,102,NULL);
            INSERT INTO operation_batch_rounds VALUES (201,1,101,NULL),(202,2,102,NULL);
            INSERT INTO operation_selection_targets VALUES (301,101,NULL,NULL,NULL),(302,102,NULL,NULL,NULL),(303,103,NULL,NULL,NULL);
            UPDATE operation_selection_targets SET canonical_target_id=id;
            INSERT INTO operation_batch_target_rounds VALUES (401,1,201,301,301,NULL),(402,2,202,302,302,NULL);
            INSERT INTO operation_batch_control_commands VALUES (501,1,201),(502,2,202);
            UPDATE operation_batch_rounds SET control_command_id=id+300;
            UPDATE operation_batch_controls SET initial_round_id=batch_id+200;
            INSERT INTO operation_batch_run_links VALUES (1,401,NULL,NULL,1,11),(2,402,2,12,2,12);
            INSERT INTO operation_projection_outbox VALUES (1,401,NULL,1),(2,402,2,2);
            INSERT INTO operation_task_dependencies VALUES (1,'native','old','native','anything'),(2,'other','old','native','keep');
            INSERT INTO account_action_batches VALUES ('old','extract_link'),('keep','check_plan');
            INSERT INTO account_action_tasks VALUES (31,'legacy-old','extract_link','failed','old',NULL),(32,'legacy-keep','check_plan','success','keep',NULL);
            INSERT INTO account_action_events VALUES (1,31),(2,32);
        """)
        self.apply()
        for table in ("operation_batches", "operation_selections", "operation_batch_controls", "operation_batch_rounds",
                      "operation_selection_targets", "operation_batch_target_rounds", "operation_batch_control_commands",
                      "operation_batch_run_links", "operation_projection_outbox", "operation_task_dependencies",
                      "account_action_tasks", "account_action_batches", "account_action_events"):
            self.assertEqual(len(self.sql(f"SELECT * FROM {table}")), 1, table)
        self.assertEqual(self.sql("SELECT action_key FROM operation_selections"), [{"action_key": "c2a"}])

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

    def test_separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id(self):
        from tests.support_pg import drop_schema, temporary_schema_name
        operation_schema = temporary_schema_name("retired_operations")
        self.sql(f'CREATE SCHEMA "{operation_schema}"')
        self.addCleanup(lambda: drop_schema(operation_schema))
        tables = self.sql("SELECT table_name FROM information_schema.tables WHERE table_schema=%s", (self.schema,))
        permits = {"operation_execution_permits", "operation_execution_permit_scopes", "operation_execution_requests"}
        for row in tables:
            name = row["table_name"]
            if (name.startswith("operation_") and name not in permits) or name in {
                "account_operation_leases", "extract_link_provider_jobs", "extract_link_payment_orders",
            }:
                self.sql(f'ALTER TABLE "{name}" SET SCHEMA "{operation_schema}"')
        self.sql("INSERT INTO operation_execution_permits(permit_id,run_id,task_type,execution_key,released_at,metadata) "
                 "VALUES ('foreign',11,'check_plan','foreign_run:11',now(),%s::jsonb)",
                 (json.dumps({"settlement_ticket": {"operation_schema": "test_foreign_operation_domain"}}),))
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": operation_schema}):
            self.apply()
        rows = self.sql(f'SELECT id FROM "{operation_schema}".operation_tasks')
        self.assertEqual(rows, [{"id": 2}])
        self.assertEqual({row["permit_id"] for row in self.sql("SELECT permit_id FROM operation_execution_permits")},
                         {"keep", "foreign"})


    def test_mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets(self):
        self.sql("""
            ALTER TABLE operation_diagnostic_manifests ADD COLUMN IF NOT EXISTS manifest JSONB;
            ALTER TABLE operation_diagnostic_manifests ADD COLUMN IF NOT EXISTS manifest_hash TEXT;
            CREATE TABLE proxy_leases(id BIGINT PRIMARY KEY,operation_task_id BIGINT,operation_run_id BIGINT);
            CREATE TABLE browser_traffic_summaries(id BIGINT PRIMARY KEY,operation_task_id BIGINT,operation_run_id BIGINT);
            INSERT INTO proxy_leases VALUES (1,1,11),(2,2,12);
            INSERT INTO browser_traffic_summaries VALUES (1,1,11),(2,2,12);
        """)
        manifest = {"version": 1, "batch_key": "mixed", "mode": "normalize", "entries": [
            {"proposal": {"run_id": "11", "run_uuid": "old-run", "task_uuid": "old-task"}},
            {"proposal": {"run_id": "12", "run_uuid": "keep-run", "task_uuid": "keep-task"}},
        ]}
        self.sql("INSERT INTO operation_diagnostic_manifests(id,task_id,task_uuid,manifest,manifest_hash) VALUES (3,2,'keep-task',%s::jsonb,'old-hash')",
                 (json.dumps(manifest),))
        self.apply()
        rows = self.sql("SELECT manifest,manifest_hash FROM operation_diagnostic_manifests WHERE id=3")
        self.assertEqual(len(rows), 1)
        self.assertEqual([entry["proposal"]["run_id"] for entry in rows[0]["manifest"]["entries"]], ["12"])
        self.assertNotEqual(rows[0]["manifest_hash"], "old-hash")
        for table in ("proxy_leases", "browser_traffic_summaries"):
            self.assertEqual(self.sql(f"SELECT id FROM {table}"), [{"id": 2}])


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


    def test_active_resource_and_unexpired_lease_block_terminal_run_cleanup(self):
        self.sql("ALTER TABLE account_operation_leases ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ DEFAULT now()-interval '1 day'")
        self.sql("UPDATE account_operation_leases SET expires_at=now()+interval '1 hour' WHERE id=1")
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        self.sql("UPDATE account_operation_leases SET expires_at=now()-interval '1 day'")
        self.sql("""ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS state TEXT DEFAULT 'released';
            ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS resource_type TEXT DEFAULT 'roxy_browser';
            ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS provider TEXT DEFAULT 'roxy';
            ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS released_at TIMESTAMPTZ;
            UPDATE operation_resources SET state='acquired' WHERE id=1;""")
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        self.assertTrue(self.retired_log.exists())
        self.assertEqual(len(self.sql("SELECT * FROM operation_tasks")), 2)

    def test_bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator(self):
        self.sql("""
            CREATE TABLE operation_bulk_mutation_commands(id BIGINT PRIMARY KEY,operation TEXT,task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,
                input_targets JSONB,targets JSONB,parameters JSONB,payload_hash TEXT,result JSONB,duplicate_count INTEGER DEFAULT 0);
            CREATE TABLE operation_bulk_mutation_receipts(command_id BIGINT REFERENCES operation_bulk_mutation_commands,
                chunk_index INTEGER,run_id BIGINT,items JSONB);
            INSERT INTO operation_tasks VALUES (3,'old-control','task_terminate_bulk','success','native','old-control',NULL,NULL,NULL);
            INSERT INTO operation_runs(id,run_uuid,task_id,status) VALUES (13,'old-control-run',3,'success');
            INSERT INTO operation_bulk_mutation_commands VALUES
                (701,'operation_terminate',NULL,'[1,2,1]','[1,2]','{}','old-hash','{"items":[{"key":1,"status":"updated"},{"key":2,"status":"updated"}]}',1),
                (702,'operation_terminate',3,'[1]','[1]','{}','old-hash','{"items":[{"key":1,"status":"updated"}]}',0),
                (703,'account_archive',NULL,'[1,2]','[1,2]','{}','keep-hash',NULL,0);
            INSERT INTO operation_bulk_mutation_receipts VALUES
                (701,0,12,'[{"key":1,"status":"updated"},{"key":2,"status":"updated"}]'),
                (702,0,13,'[{"key":1,"status":"updated"}]');
        """)
        self.apply()
        rows = self.sql("SELECT id,targets,input_targets,result FROM operation_bulk_mutation_commands ORDER BY id")
        self.assertEqual([row["id"] for row in rows], [701, 703])
        self.assertEqual(rows[0]["targets"], [2])
        self.assertEqual(rows[0]["input_targets"], [2])
        self.assertEqual([item["key"] for item in rows[0]["result"]["items"]], [2])
        self.assertEqual(rows[1]["targets"], [1, 2], "账号目标与任务数字相同仍须保留")
        self.assertEqual(self.sql("SELECT items FROM operation_bulk_mutation_receipts"),
                         [{"items": [{"key": 2, "status": "updated"}]}])
        self.assertEqual(self.sql("SELECT id FROM operation_tasks"), [{"id": 2}])
        self.assertEqual(self.sql("SELECT id FROM operation_runs"), [{"id": 12}])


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
        from core.storage import records
        from core.storage.operations import schema
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema}):
            records.reset_ready()
            records.init()
            records.init()
            schema.reset_ready()
            schema.init_operation_schema()
            with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                cur.execute(f'SELECT version FROM "{self.schema}".record_store_schema_migrations ORDER BY version')
                self.assertEqual([row["version"] for row in cur.fetchall()], list(range(1, 11)))
                cur.execute("SELECT to_regclass(%s) AS name", (f"{self.schema}.extract_link_provider_jobs",))
                self.assertIsNone(cur.fetchone()["name"])


class RetiredFeaturesRealBulkTests(PostgresTestCase):
    def setUp(self):
        from core.storage.operations import bulk_schema, schema
        self.environment = patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema,
            "ACCOUNT_TASK_DB_SCHEMA": self.schema, "TURB_LEGACY_LOG_ROOTS": "[]"})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        schema.reset_ready()
        bulk_schema._READY_KEY = ""
        bulk_schema.init()
        self.execute("ALTER TABLE operation_selection_targets ENABLE TRIGGER bulk_frozen_target")

    def execute(self, sql, args=None):
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(f'SET LOCAL search_path TO "{self.schema}"')
            cur.execute(sql, args)
            return cur.fetchall() if cur.description else []

    def real_frozen_fixture(self):
        self.execute("""
            INSERT INTO operation_batches(id,batch_uuid,source_system,source_id,batch_type,title,status) VALUES
              (1,'old-batch','native','old-batch','extract_link','退役','success'),
              (2,'keep-batch','native','keep-batch','plan_check','保留','success');
            INSERT INTO operation_tasks(id,task_uuid,source_system,source_id,task_type,target_type,requested_action,status,batch_id) VALUES
              (1,'old-task','native','old-task','extract_link','account','extract_link','success',1),
              (2,'keep-task','native','keep-task','plan_check','account','plan_check','success',2);
            INSERT INTO operation_runs(id,run_uuid,task_id,run_no,source_system,source_id,status,batch_id) VALUES
              (11,'old-run',1,1,'native','old-run','success',1),(12,'keep-run',2,1,'native','keep-run','success',2);
            INSERT INTO operation_selections(id,selection_kind,request_key,request_hash,query_version,query_spec,action_key,
              action_version,parameters_hash,config_revision,status,total_count,selected_at,expires_at)
            OVERRIDING SYSTEM VALUE VALUES
              (101,'explicit_ids','old-selection','hash',1,'{}','extract_link',1,'hash','test','preparing',1,now(),now()),
              (102,'explicit_ids','keep-selection','hash',1,'{}','plan_check',1,'hash','test','preparing',1,now(),now()),
              (103,'retry_members','old-retry','hash',1,'{}','extract_link',1,'hash','test','preparing',1,now(),now()),
              (104,'retry_members','keep-cross-reference','hash',1,'{}','plan_check',1,'hash','test','preparing',1,now(),now());
            INSERT INTO operation_selection_targets(id,selection_id,target_kind,target_id,ordinal,display_snapshot,baseline)
            OVERRIDING SYSTEM VALUE VALUES
              (301,101,'account',1,1,'{"label":"old"}','{"old":true}'),
              (302,102,'account',2,1,'{"label":"keep"}','{"keep":true}'),
              (303,103,'account',1,1,'{"label":"old-retry"}','{"old":true}'),
              (304,104,'account',2,1,'{"label":"keep-cross"}','{"keep":true}');
            UPDATE operation_selection_targets SET canonical_target_id=id WHERE id IN (301,302);
            INSERT INTO operation_batch_controls(batch_id,manager_version,selection_id,action_key,action_version,result_version,
              parameters,config_snapshot,config_revision,request_key,request_hash,state,desired_workers,counts) VALUES
              (1,1,101,'extract_link',1,1,'{}','{}','test','old-control','hash','ended',1,'{}'),
              (2,1,102,'plan_check',1,1,'{}','{}','test','keep-control','hash','ended',1,'{}');
            INSERT INTO operation_batch_rounds(id,batch_id,round_no,request_kind,request_key,request_hash,state,member_selection_id)
            OVERRIDING SYSTEM VALUE VALUES
              (201,1,1,'initial','old-round','hash','completed',101),
              (202,2,1,'initial','keep-round','hash','completed',102),
              (203,1,2,'manual_retry','old-retry-round','hash','completed',103);
            INSERT INTO operation_batch_target_rounds(id,batch_id,round_id,member_target_id,canonical_target_id,ordinal,
                admission_state,chain_state,result_version)
            OVERRIDING SYSTEM VALUE VALUES
              (401,1,201,301,301,1,'submitted','closed',1),(402,2,202,302,302,1,'submitted','closed',1);
            UPDATE operation_selection_targets SET canonical_target_id=301,source_target_round_id=401 WHERE id=303;
            UPDATE operation_selection_targets SET canonical_target_id=301,source_target_round_id=401 WHERE id=304;
            INSERT INTO operation_batch_target_rounds(id,batch_id,round_id,member_target_id,canonical_target_id,ordinal,
                admission_state,chain_state,result_version,retry_from_target_round_id)
            OVERRIDING SYSTEM VALUE VALUES (403,1,203,303,301,1,'submitted','closed',1,401);
            INSERT INTO operation_batch_run_links(target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,
              execution_generation,relation) VALUES
              (401,1,11,1,11,'extract_link',1,'owned_root'),(402,2,12,2,12,'plan_check',1,'owned_root');
            UPDATE operation_selections SET status='consumed',consumed_by_batch_id=1 WHERE id=101;
            UPDATE operation_selections SET status='consumed',consumed_by_batch_id=2 WHERE id=102;
            UPDATE operation_selections SET status='consumed',consumed_by_round_id=203 WHERE id=103;
            UPDATE operation_selections SET status='ready' WHERE id=104;
        """)

    def test_real_frozen_selection_migration_preserves_keep_targets_and_restores_guard(self):
        from psycopg.errors import CheckViolation
        from core.storage.retired_features import apply_retirement
        self.real_frozen_fixture()
        before = self.execute("SELECT * FROM operation_selection_targets WHERE id IN (302,304) ORDER BY id")
        with self.assertRaises(CheckViolation):
            self.execute("UPDATE operation_selection_targets SET canonical_target_id=NULL WHERE id=303")
        with postgres.connect(row_factory=dict_row) as conn:
            apply_retirement(conn)
        after = self.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        self.assertEqual(after[0], before[0], "完全无关的保留目标必须逐字段不变")
        expected_cross = {**before[1], "canonical_target_id": None, "source_target_round_id": None}
        self.assertEqual(after[1], expected_cross, "保留证据只解除已删除引用")
        self.assertEqual(self.execute("SELECT id FROM operation_tasks"), [{"id": 2}])
        self.assertEqual(self.execute("SELECT id FROM operation_batch_rounds"), [{"id": 202}])
        self.assertEqual(self.execute("SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"),
                         [{"tgenabled": "O"}])
        with self.assertRaises(CheckViolation):
            self.execute("UPDATE operation_selection_targets SET display_snapshot='{}' WHERE id=302")
        with postgres.connect(row_factory=dict_row) as conn:
            apply_retirement(conn)
        self.assertEqual(self.execute("SELECT * FROM operation_selection_targets ORDER BY id"), after)

    def test_three_bulk_producer_payload_hashes_allow_original_idempotency_reuse(self):
        from core.operations.action_service import _team_bulk_payload_hash
        from core.operations.bulk_mutation_worker import _digest
        from core.storage.operations import bulk_mutations as commands
        from core.storage.retired_features import apply_retirement
        self.execute("""
            INSERT INTO operation_tasks(id,task_uuid,source_system,source_id,task_type,target_type,requested_action,status) VALUES
              (1,'old-hash-task','native','old-hash-task','extract_link','account','extract_link','success'),
              (2,'keep-hash-task','native','keep-hash-task','plan_check','account','plan_check','success');
            INSERT INTO operation_runs(id,run_uuid,task_id,run_no,source_system,source_id,status) VALUES
              (11,'old-hash-run',1,1,'native','old-hash-run','success'),(12,'keep-hash-run',2,1,'native','keep-hash-run','success');
        """)
        commands.init()
        producers = [
            ("operation_terminate", {}, [1, 2, 10], [2, 10],
             _digest({"operation": "operation_terminate", "targets": [2, 10], "parameters": {}})),
            ("task_center_team_retry", {"action": "retry"}, [1, 10, 2], [10, 2],
             _team_bulk_payload_hash("retry", [10, 2])),
            ("task_diagnostic_correct", {"manifest_id": "kept-manifest"}, [11, 12, 100], [12, 100],
             _digest({"operation": "task_diagnostic_correct", "targets": [100, 12], "parameters": {"manifest_id": "kept-manifest"}})),
        ]
        for operation, parameters, original, kept, expected_hash in producers:
            with postgres.connect(row_factory=dict_row) as conn:
                commands.create_command(operation=operation,request_key_hash=operation,payload_hash="old-hash",
                    input_targets=original,targets=original,parameters=parameters,chunk_size=10,duplicate_count=0,conn=conn)
        with postgres.connect(row_factory=dict_row) as conn:
            apply_retirement(conn)
        for operation, parameters, original, kept, expected_hash in producers:
            with self.subTest(operation=operation), postgres.connect(row_factory=dict_row) as conn:
                command, reused = commands.create_command(operation=operation,request_key_hash=operation,
                    payload_hash=expected_hash,input_targets=kept,targets=kept,parameters=parameters,chunk_size=10,
                    duplicate_count=0,conn=conn)
                self.assertTrue(reused)
                self.assertEqual(command["targets"], kept)

    def test_all_migration_target_schemas_are_guarded_before_metadata_reads(self):
        from core.storage.retired_features import apply_retirement
        for key in ("OPERATION_TASK_DB_SCHEMA", "ACCOUNT_TASK_DB_SCHEMA"):
            for unsafe in ("public", "other_business"):
                with self.subTest(key=key, unsafe=unsafe), patch.dict(os.environ, {key: unsafe}):
                    with patch("core.storage.retired_features._Cleanup", side_effect=AssertionError("禁止读取目标元数据")):
                        with postgres.connect(row_factory=dict_row) as conn:
                            with self.assertRaisesRegex(RuntimeError, "retired_features_unsafe_test_schema"):
                                apply_retirement(conn)

    def test_precise_trigger_maintenance_restores_disabled_replica_and_always_modes(self):
        from core.storage.retired_features import apply_retirement
        from tests.support_pg import truncate_schema
        for state, instruction in (("D", "DISABLE"), ("R", "ENABLE REPLICA"), ("A", "ENABLE ALWAYS")):
            with self.subTest(state=state):
                self.real_frozen_fixture()
                self.execute(f"ALTER TABLE operation_selection_targets {instruction} TRIGGER bulk_frozen_target")
                with postgres.connect(row_factory=dict_row) as conn:
                    apply_retirement(conn)
                self.assertEqual(self.execute("SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"),
                                 [{"tgenabled": state}])
                truncate_schema(self.schema)

    def test_precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state(self):
        from core.storage.retired_features import _Cleanup, apply_retirement
        self.real_frozen_fixture()
        before = self.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        original = _Cleanup.run
        def injected(instance, sql, args=()):
            result = original(instance, sql, args)
            if sql.startswith("UPDATE ") and 'SET source_target_round_id=NULL' in sql:
                raise RuntimeError("迁移精准维护注入失败")
            return result
        with patch.object(_Cleanup, "run", injected):
            with self.assertRaisesRegex(RuntimeError, "精准维护注入失败"):
                with postgres.connect(row_factory=dict_row) as conn:
                    apply_retirement(conn)
        self.assertEqual(self.execute("SELECT * FROM operation_selection_targets ORDER BY id"), before)
        self.assertEqual(self.execute("SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"),
                         [{"tgenabled": "O"}])

    def test_foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks(self):
        from core.storage.operations import bulk_mutations as commands
        from core.storage.retired_features import apply_retirement
        expected = {
            "idx_operation_tasks_parent": ("operation_tasks", "parent_task_id"),
            "idx_operation_tasks_root": ("operation_tasks", "root_task_id"),
            "idx_run_link_task": ("operation_batch_run_links", "task_id"),
            "idx_projection_task": ("operation_projection_outbox", "task_id"),
            "idx_bulk_mutation_commands_task": ("operation_bulk_mutation_commands", "task_id"),
        }
        commands.init()
        def assert_indexes():
            rows = self.execute("""SELECT c.relname AS index_name,t.relname AS table_name,
                i.indisvalid,i.indisready,a.attname AS leading_column,pg_get_expr(i.indpred,i.indrelid) AS predicate
                FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
                JOIN pg_class t ON t.oid=i.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace
                JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=i.indkey[0]
                WHERE n.nspname=%s AND c.relname=ANY(%s)""", (self.schema,list(expected)))
            self.assertEqual({row["index_name"] for row in rows}, set(expected))
            for row in rows:
                self.assertEqual((row["table_name"],row["leading_column"]),expected[row["index_name"]])
                self.assertTrue(row["indisvalid"] and row["indisready"])
                self.assertIsNone(row["predicate"], "完整索引覆盖任意非空外键值")
        assert_indexes()
        for name in expected:
            self.execute(f'DROP INDEX "{name}"')
        self.real_frozen_fixture()
        keep_tasks = self.execute("SELECT * FROM operation_tasks WHERE id=2")
        keep_runs = self.execute("SELECT * FROM operation_runs WHERE id=12")
        with postgres.connect(row_factory=dict_row) as conn:
            apply_retirement(conn)
        assert_indexes()
        with postgres.connect(row_factory=dict_row) as conn:
            apply_retirement(conn)
        assert_indexes()
        self.assertEqual(self.execute("SELECT * FROM operation_tasks"),keep_tasks)
        self.assertEqual(self.execute("SELECT * FROM operation_runs"),keep_runs)
