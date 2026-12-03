"""历史清单只读预览、审批内容校验及原批量任务的崩溃恢复。"""
import copy
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase


class DiagnosticManifestExecutionTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store
        from core.operations import bulk_mutation_worker as worker, task_gateway, run_log, concurrency
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        for name in ("_DEFINITIONS", "_HANDLERS"):
            self.enterContext(patch.dict(getattr(worker, name)))
        for name in ("_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS", "_OPERATION_HANDLERS",
                     "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES", "_OPERATION_HANDLER_ALLOWLISTS"):
            self.enterContext(patch.dict(getattr(task_gateway, name)))
        self.enterContext(patch.dict(concurrency._ALIASES))
        self.enterContext(patch.object(worker, "_RUNTIME_REGISTERED", worker._RUNTIME_REGISTERED))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        store.reset_ready()
        store.init()

    def seed(self, count=1):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {common._table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,requested_action,status,completed_at)
                SELECT 'history-task-'||i,'native_operations','history-task-'||i,'twofa_setup','account','twofa_setup','failed',now()
                FROM generate_series(1,%s) i RETURNING id""", (count,))
            task_ids = [row["id"] for row in cur.fetchall()]
            cur.execute(f"""INSERT INTO {common._table('operation_runs')}
                (run_uuid,task_id,run_no,source_system,source_id,status,execution_id,completed_at,error_code,error_message)
                SELECT 'history-run-'||id,id,1,'native_operations','history-run-'||id,'failed','execution-'||id,now(),
                    'internal.storage','合成存储失败' FROM {common._table('operation_tasks')} WHERE id=ANY(%s) RETURNING id""", (task_ids,))
            return [str(row["id"]) for row in cur.fetchall()]

    def count(self, table):
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS n FROM {common._table(table)}")
            return cur.fetchone()["n"]

    @contextmanager
    def without_legacy_sources(self):
        self.assertEqual(common._schema_name(), self.schema)
        tables = ("account_action_tasks", "registration_jobs")
        with common._connect() as conn, conn.cursor() as cur:
            for table in tables:
                cur.execute(f"ALTER TABLE {common._table(table)} RENAME TO diagnostic_hidden_{table}")
        try:
            yield
            with common._connect() as conn, conn.cursor() as cur:
                for table in tables:
                    cur.execute("SELECT to_regclass(%s) AS relation", (common._table(table),))
                    self.assertIsNone(cur.fetchone()["relation"])
        finally:
            with common._connect() as conn, conn.cursor() as cur:
                for table in tables:
                    cur.execute(f"ALTER TABLE {common._table('diagnostic_hidden_' + table)} RENAME TO {table}")

    def test_native_preview_does_not_require_legacy_source_tables(self):
        from core.operations import diagnostic_maintenance as maintenance
        ids = self.seed()
        with self.without_legacy_sources():
            preview = maintenance.preview_diagnostics(ids, batch_key="missing-sources-preview")
            self.assertEqual(preview["coverage"]["legacy"], 1)
            entry, = preview["manifest"]["entries"]
            self.assertEqual(entry["proposal"]["after_diagnostic"]["primary"]["reason_code"], "internal.storage")
            self.assertEqual(self.count("operation_diagnostic_manifests"), 0)
            self.assertEqual(self.count("operation_diagnostic_revisions"), 0)

    def test_native_manifest_submission_recomputes_without_legacy_source_tables(self):
        from core.operations import diagnostic_maintenance as maintenance, task_gateway
        ids = self.seed()
        manifest = maintenance.preview_diagnostics(ids, batch_key="missing-sources-submit")["manifest"]
        with self.without_legacy_sources(), patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key="missing-sources-submit")
            self.assertEqual(submitted["target_count"], 1)
            self.assertEqual(self.count("operation_diagnostic_manifests"), 1)
            self.assertEqual(self.count("operation_diagnostic_revisions"), 0)

    def test_native_manifest_worker_and_ready_validation_work_without_legacy_sources(self):
        from core.operations import diagnostic_maintenance as maintenance, bulk_mutation_worker as worker, task_gateway
        ids = self.seed()
        manifest = maintenance.preview_diagnostics(ids, batch_key="missing-sources-worker")["manifest"]
        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key="missing-sources-worker")
        run = store.claim_run(submitted["run_id"], execution_id="missing-sources-worker", worker_pid=123)
        context = task_gateway.OperationHandlerContext(run, execution_id="missing-sources-worker")
        with self.without_legacy_sources():
            result = worker._handle_claimed_bulk_mutation(context)
            self.assertEqual(result.summary["updated_count"], 1)
            self.assertEqual(self.count("operation_diagnostic_revisions"), 1)
            preview = maintenance.preview_diagnostics(ids, batch_key="missing-sources-ready")
            self.assertEqual(preview["coverage"]["ready"], 1)
            self.assertEqual(preview["manifest"]["entries"], [])
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT status,error_code,diagnostic_revision,diagnostic "
                            f"FROM {common._table('operation_runs')} WHERE id=%s", (int(ids[0]),))
                target = cur.fetchone()
            self.assertEqual(target["status"], "failed")
            self.assertEqual(target["error_code"], "internal.storage")
            self.assertEqual(target["diagnostic_revision"], 1)
            self.assertEqual(target["diagnostic"]["primary"]["reason_code"], "internal.storage")

    def test_preview_is_read_only_and_modified_after_is_rejected_before_command(self):
        from core.operations import diagnostic_maintenance as maintenance
        ids = self.seed(2)
        manifest = maintenance.preview_diagnostics(ids, batch_key="preview-test")["manifest"]
        self.assertEqual(self.count("operation_diagnostic_manifests"), 0)
        self.assertEqual(self.count("operation_diagnostic_revisions"), 0)
        changed = copy.deepcopy(manifest)
        changed["entries"][0]["proposal"]["after_diagnostic"]["primary"]["reason_code"] = "external.network"
        with self.assertRaisesRegex(ValueError, "清单"):
            maintenance.apply_manifest(changed, idempotency_key="changed")
        self.assertEqual(self.count("operation_diagnostic_manifests"), 0)
        self.assertIsNone(store.get_run(int(ids[0]))["diagnostic"])

    def test_full_command_interrupt_resume_and_repeat_have_one_revision_per_target(self):
        from core.operations import diagnostic_maintenance as maintenance, bulk_mutation_worker as worker, task_gateway
        from core.storage.operations import bulk_mutations as commands
        ids = self.seed(101)
        manifest = maintenance.preview_diagnostics(ids, batch_key="resume-test", limit=200)["manifest"]
        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key="resume-test")
        command = commands.get_command(submitted["command_id"])
        self.assertEqual(command["chunk_size"], 100)
        self.assertEqual(set(command["parameters"]), {"manifest_id"})
        run = store.claim_run(submitted["run_id"], execution_id="test-maintenance", worker_pid=123)
        context = task_gateway.OperationHandlerContext(run, execution_id="test-maintenance")
        original = worker._HANDLERS["task_diagnostic_correct"]
        calls = 0
        def interrupted(chunk, parameters, *, conn):
            nonlocal calls
            calls += 1
            value = original.callback(chunk, parameters, conn=conn)
            if calls == 2:
                raise KeyboardInterrupt("分块提交前断开")
            return value
        worker.register_bulk_mutation_handler("task_diagnostic_correct", interrupted,
            parameter_allowlist=("manifest_id",), chunk_size=100)
        with self.assertRaisesRegex(KeyboardInterrupt, "分块提交前断开"):
            worker._handle_claimed_bulk_mutation(context)
        self.assertEqual(self.count("operation_diagnostic_revisions"), 100)
        maintenance.register_handlers()
        result = worker._handle_claimed_bulk_mutation(context)
        self.assertEqual(result.summary["updated_count"], 101)
        self.assertEqual(self.count("operation_diagnostic_revisions"), 101)
        with patch.object(task_gateway, "notify_dispatch"):
            again = maintenance.apply_manifest(manifest, idempotency_key="resume-test")
        self.assertEqual(again["command_id"], submitted["command_id"])
        self.assertEqual(self.count("operation_diagnostic_manifests"), 1)
        self.assertEqual(self.count("operation_diagnostic_revisions"), 101)

    def test_source_change_between_preview_and_apply_is_skipped_not_overwritten(self):
        from core.operations import diagnostic_maintenance as maintenance, bulk_mutation_worker as worker, task_gateway
        ids = self.seed()
        manifest = maintenance.preview_diagnostics(ids, batch_key="conflict-test")["manifest"]
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET error_message='新证据' WHERE id=%s", (int(ids[0]),))
        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key="conflict-test")
        run = store.claim_run(submitted["run_id"], execution_id="test-conflict", worker_pid=123)
        result = worker._handle_claimed_bulk_mutation(task_gateway.OperationHandlerContext(run, execution_id="test-conflict"))
        self.assertEqual(result.summary["skipped_count"], 1)
        self.assertIsNone(store.get_run(int(ids[0]))["diagnostic"])
        self.assertEqual(self.count("operation_diagnostic_revisions"), 0)

    def test_http_preview_apply_status_and_malformed_input(self):
        import logging
        from flask import Flask
        from core.operations import task_gateway
        from webui.routes.operations import create_operations_blueprint
        from webui.runtime import WebUIContext
        ids = self.seed()
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        client = app.test_client()
        response = client.post("/api/operations/diagnostics/preview", json={"run_ids": ids, "batch_key": "api-test"})
        self.assertEqual(response.status_code, 200)
        preview = response.get_json()
        self.assertEqual(preview["coverage"]["legacy"], 1)
        self.assertEqual(preview["manifest"]["entries"][0]["proposal"]["run_id"], ids[0])
        with patch.object(task_gateway, "notify_dispatch"):
            response = client.post("/api/operations/diagnostics/apply", json={"manifest": preview["manifest"]},
                headers={"Idempotency-Key": "api-test"})
        self.assertEqual(response.status_code, 200)
        submitted = response.get_json()
        self.assertIsInstance(submitted["command_id"], str)
        self.assertEqual(client.get(f"/api/operations/diagnostics/manifests/{submitted['manifest_id']}").status_code, 200)
        self.assertEqual(client.post("/api/operations/diagnostics/apply", json={"manifest": {}}).status_code, 400)
        self.assertEqual(client.get("/api/operations/diagnostics/manifests/9223372036854775807").status_code, 404)

    def test_old_failure_event_without_domain_summary_is_materialized_from_owned_evidence(self):
        from core.operations import diagnostic_maintenance as maintenance
        run_id = self.seed()[0]
        run = store.get_run(int(run_id))
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_runs')} SET error_code=NULL,error_message='' WHERE id=%s", (int(run_id),))
            cur.execute(f"""INSERT INTO {common._table('operation_events')}
                (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,error_code)
                VALUES ('failure-only',%s,%s,'test','failure-only','stage.failed','twofa','写回失败','internal.storage') RETURNING id""",
                (run["task_id"], int(run_id)))
            event_id = str(cur.fetchone()["id"])
        preview = maintenance.preview_diagnostics([run_id])
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "internal.storage")
        self.assertEqual(diagnostic["primary"]["evidence"]["refs"][0]["event_id"], event_id)
        self.assertEqual(len(diagnostic["basis"]["evidence_tokens"]), 1)

    def test_plan_preview_uses_final_country_receipt_and_discards_recovered_401(self):
        from core.operations import diagnostic_maintenance as maintenance
        from psycopg.types.json import Jsonb
        run_id = int(self.seed()[0])
        run = store.get_run(run_id)
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_tasks')} SET task_type='plan_check' WHERE id=%s", (run["task_id"],))
            cur.execute(f"UPDATE {common._table('operation_runs')} SET status='partial_success',error_code=NULL,error_message='',result_summary='{{\"ok\":true}}' WHERE id=%s", (run_id,))
            for ordinal, detail in enumerate((
                {"ok": False, "country": "US", "error": "curl: (6) Could not resolve host"},
                {"ok": False, "country": "JP", "http_status": 401},
                {"ok": True, "country": "JP", "http_status": 200},
            )):
                cur.execute(f"""INSERT INTO {common._table('operation_events')}
                    (event_uuid,task_id,run_id,source_system,source_id,event_type,stage,message,detail)
                    VALUES (%s,%s,%s,'test',%s,'promotion.query.recorded','plan_check','正式回执',%s)""",
                    (f"country-{ordinal}", run["task_id"], run_id, str(ordinal), Jsonb(detail)))
        preview = maintenance.preview_diagnostics([str(run_id)])
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        issue, = diagnostic["issues"]
        self.assertEqual(issue["reason_code"], "network_dns_failed")
        self.assertEqual(issue["evidence"]["country"], "US")
        self.assertFalse(any(item.get("reason_code") == "token_invalid_or_expired" for item in diagnostic["issues"]))

    def test_legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance(self):
        from core.storage import records, registration
        from core.operations import diagnostic_maintenance as maintenance
        from core.storage.operations import diagnostic_revisions
        registration.reset_ready()
        registration.init()
        job_id = records.insert_row(records.JOBS, {
            "job_uuid": "historical-registration-job", "status": "failed", "job_type": "registration",
            "created_at": "2026-10-08T12:00:00Z", "updated_at": "2026-10-08T12:02:00Z",
            "completed_at": "2026-10-08T12:02:00Z", "error_message": "合成旧摘要",
        })
        store.sync_registration_job(job_id)
        job = records.get_row(records.JOBS, job_id)
        original = registration.start_run(job["attempt_id"], job_id=job_id,
            action_type="registration", execution_id="actual-registration-execution", initial_status="running")
        registration.finish_run(original["id"], status="failed", result_summary={
            "cause_code": "protocol_post_otp_transport_failed",
            "registration_diagnostics": {"operation": "otp_validate", "http_status": 403},
        })
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE source_system='registration_jobs' AND source_id=%s", (str(job_id),))
            run_id = cur.fetchone()["id"]
            cur.execute(f"UPDATE {common._table('operation_runs')} SET diagnostic=NULL,diagnostic_revision=0 WHERE id=%s", (run_id,))
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="registration-old")
        proposal = preview["manifest"]["entries"][0]["proposal"]
        self.assertEqual(proposal["after_diagnostic"]["primary"]["evidence"]["http_status"], 403)
        self.assertEqual(proposal["after_diagnostic"]["scope"]["execution_id"], "historical-registration-job")
        with common._connect() as conn, conn.cursor() as cur:
            applied = diagnostic_revisions.apply_diagnostic_correction_cur(cur, proposal=proposal, change_key="registration-old")
        self.assertEqual(applied["status"], "applied")
        task_id = store.get_run(run_id)["task_id"]
        snapshot = store.get_run(run_id)
        self.assertEqual(store.get_task(task_id)["diagnostic_state"], "ready")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('registration_runs')} SET result_summary=jsonb_set(result_summary,'{{registration_diagnostics,http_status}}','429') WHERE id=%s", (original["id"],))
        current = store.get_task(task_id)
        self.assertEqual(current["diagnostic_state"], "ready")
        for field in ("diagnostic", "diagnostic_revision"):
            self.assertEqual(current[field], snapshot[field], field)
        persisted = store.get_run(run_id)
        for field in ("diagnostic", "diagnostic_revision", "diagnostic_updated_at"):
            self.assertEqual(persisted[field], snapshot[field], field)
        refreshed = maintenance.preview_diagnostics([str(run_id)], batch_key="registration-changed")
        self.assertEqual(refreshed["coverage"]["stale"], 1)

    def test_preview_materializes_registration_request_unknown_and_manual_reconcile(self):
        from core.storage import records
        from core.operations import diagnostic_maintenance as maintenance
        ids = []
        for status in ("request_unknown", "manual_reconcile"):
            job_id = records.insert_row(records.JOBS, {
                "job_uuid": f"historical-{status}", "status": status, "job_type": "registration",
                "created_at": "2026-10-08T12:00:00Z", "updated_at": "2026-10-08T12:02:00Z",
                "completed_at": "2026-10-08T12:02:00Z", "error_message": "旧注册结果待核验",
            })
            store.sync_registration_job(job_id)
            with common._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {common._table('operation_runs')} SET diagnostic=NULL,diagnostic_revision=0 "
                            "WHERE source_system='registration_jobs' AND source_id=%s RETURNING id", (str(job_id),))
                ids.append(str(cur.fetchone()["id"]))
        preview = maintenance.preview_diagnostics(ids)
        self.assertEqual(preview["coverage"]["legacy"], 2)
        self.assertEqual({entry["proposal"]["run_id"] for entry in preview["manifest"]["entries"]}, set(ids))
