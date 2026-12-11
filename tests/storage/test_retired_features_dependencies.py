"""退役迁移对保留任务、批次与结算依赖的影响。"""

from __future__ import annotations

import json
import os
from unittest.mock import patch


from tests.storage.retired_features_support import RetiredFeaturesFixture


class RetiredFeaturesDependencyTests(RetiredFeaturesFixture):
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
