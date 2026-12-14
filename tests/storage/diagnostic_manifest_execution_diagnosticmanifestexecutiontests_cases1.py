from tests.storage_support import storage_regression_hooks as hooks

"""DiagnosticManifestExecutionTests 的分组测试；原测试类保留收集身份和生命周期。"""

import copy
from unittest.mock import patch
from core.storage.operations import store
from tests.storage_support import diagnostic_manifest_execution_scenario
from tests.storage_support import diagnostic_manifest_execution_database_facts1


class DiagnosticManifestExecutionTestsCases1:
    def test_native_preview_does_not_require_legacy_source_tables(self):
        from core.operations import diagnostic_maintenance as maintenance

        ids = self.seed()
        with self.without_legacy_sources():
            preview = maintenance.preview_diagnostics(ids, batch_key="missing-sources-preview")
            self.assertEqual(preview["coverage"]["legacy"], 1)
            (entry,) = preview["manifest"]["entries"]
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
            target = diagnostic_manifest_execution_database_facts1.native_manifest_worker_and_ready_validation_work_without_legacy_sources_facts_2(
                ids
            )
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
        interrupted = hooks.InterruptedDiagnosticChunk()

        worker.register_bulk_mutation_handler(
            "task_diagnostic_correct", interrupted, parameter_allowlist=("manifest_id",), chunk_size=100
        )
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
        diagnostic_manifest_execution_scenario.source_change_between_preview_and_apply_is_skipped_not_overwritten_database_4(
            ids
        )
        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key="conflict-test")
        run = store.claim_run(submitted["run_id"], execution_id="test-conflict", worker_pid=123)
        result = worker._handle_claimed_bulk_mutation(
            task_gateway.OperationHandlerContext(run, execution_id="test-conflict")
        )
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
            response = client.post(
                "/api/operations/diagnostics/apply",
                json={"manifest": preview["manifest"]},
                headers={"Idempotency-Key": "api-test"},
            )
        self.assertEqual(response.status_code, 200)
        submitted = response.get_json()
        self.assertIsInstance(submitted["command_id"], str)
        self.assertEqual(
            client.get(f"/api/operations/diagnostics/manifests/{submitted['manifest_id']}").status_code, 200
        )
        self.assertEqual(client.post("/api/operations/diagnostics/apply", json={"manifest": {}}).status_code, 400)
        self.assertEqual(client.get("/api/operations/diagnostics/manifests/9223372036854775807").status_code, 404)

    def test_old_failure_event_without_domain_summary_is_materialized_from_owned_evidence(self):
        from core.operations import diagnostic_maintenance as maintenance

        run_id = self.seed()[0]
        run = store.get_run(int(run_id))
        event_id = diagnostic_manifest_execution_scenario.old_failure_event_without_domain_summary_is_materialized_from_owned_evidence_database_4(
            run, run_id
        )
        preview = maintenance.preview_diagnostics([run_id])
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        self.assertEqual(diagnostic["primary"]["reason_code"], "internal.storage")
        self.assertEqual(diagnostic["primary"]["evidence"]["refs"][0]["event_id"], event_id)
        self.assertEqual(len(diagnostic["basis"]["evidence_tokens"]), 1)
