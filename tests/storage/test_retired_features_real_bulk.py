"""用实际任务中心表和冻结触发器验证退役迁移。"""

from __future__ import annotations

import os
from unittest.mock import patch

from psycopg.rows import dict_row

from core.storage import postgres
from tests.support_pg import PostgresTestCase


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
