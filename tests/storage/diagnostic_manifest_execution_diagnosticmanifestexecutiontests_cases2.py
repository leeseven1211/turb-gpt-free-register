"""DiagnosticManifestExecutionTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core.storage.operations import store
from tests.storage_support import record_fixtures
from tests.storage_support import diagnostic_manifest_execution_scenario
from tests.storage_support import diagnostic_manifest_execution_database_facts1
from tests.storage_support import diagnostic_manifest_execution_transaction_facts1
from tests.storage_support import (
    diagnostic_manifest_execution_diagnosticmanifestexecutiontests_cases2_transaction_facts1,
)


class DiagnosticManifestExecutionTestsCases2:
    def test_plan_preview_uses_final_country_receipt_and_discards_recovered_401(self):
        from core.operations import diagnostic_maintenance as maintenance

        run_id = int(self.seed()[0])
        run = store.get_run(run_id)
        diagnostic_manifest_execution_scenario.plan_preview_uses_final_country_receipt_and_discards_recovered_401_database_5(
            run, run_id
        )
        preview = maintenance.preview_diagnostics([str(run_id)])
        diagnostic = preview["manifest"]["entries"][0]["proposal"]["after_diagnostic"]
        (issue,) = diagnostic["issues"]
        self.assertEqual(issue["reason_code"], "network_dns_failed")
        self.assertEqual(issue["evidence"]["country"], "US")
        self.assertFalse(any(item.get("reason_code") == "token_invalid_or_expired" for item in diagnostic["issues"]))

    def test_legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance(self):
        from core.storage import registration
        from core.operations import diagnostic_maintenance as maintenance

        registration.reset_ready()
        registration.init()
        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "historical-registration-job",
                "status": "failed",
                "job_type": "registration",
                "created_at": "2026-10-08T12:00:00Z",
                "updated_at": "2026-10-08T12:02:00Z",
                "completed_at": "2026-10-08T12:02:00Z",
                "error_message": "合成旧摘要",
            }
        )
        store.sync_registration_job(job_id)
        job = record_fixtures.snapshot_registration_job(job_id)
        original = registration.start_run(
            job["attempt_id"],
            job_id=job_id,
            action_type="registration",
            execution_id="actual-registration-execution",
            initial_status="running",
        )
        registration.finish_run(
            original["id"],
            status="failed",
            result_summary={
                "cause_code": "protocol_post_otp_transport_failed",
                "registration_diagnostics": {"operation": "otp_validate", "http_status": 403},
            },
        )
        run_id = diagnostic_manifest_execution_diagnosticmanifestexecutiontests_cases2_transaction_facts1.legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_facts_1(
            job_id
        )
        preview = maintenance.preview_diagnostics([str(run_id)], batch_key="registration-old")
        proposal = preview["manifest"]["entries"][0]["proposal"]
        self.assertEqual(proposal["after_diagnostic"]["primary"]["evidence"]["http_status"], 403)
        self.assertEqual(proposal["after_diagnostic"]["scope"]["execution_id"], "historical-registration-job")
        applied = diagnostic_manifest_execution_transaction_facts1.legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_facts_1(
            proposal
        )
        self.assertEqual(applied["status"], "applied")
        task_id = store.get_run(run_id)["task_id"]
        snapshot = store.get_run(run_id)
        self.assertEqual(store.get_task(task_id)["diagnostic_state"], "ready")
        diagnostic_manifest_execution_scenario.legacy_registration_source_change_keeps_snapshot_until_explicit_maintenance_database_21(
            original
        )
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
        from core.operations import diagnostic_maintenance as maintenance

        ids = []
        for status in ("request_unknown", "manual_reconcile"):
            job_id = record_fixtures.create_registration_job(
                {
                    "job_uuid": f"historical-{status}",
                    "status": status,
                    "job_type": "registration",
                    "created_at": "2026-10-08T12:00:00Z",
                    "updated_at": "2026-10-08T12:02:00Z",
                    "completed_at": "2026-10-08T12:02:00Z",
                    "error_message": "旧注册结果待核验",
                }
            )
            store.sync_registration_job(job_id)
            diagnostic_manifest_execution_database_facts1.preview_materializes_registration_request_unknown_and_manual_reconcile_facts_3(
                ids, job_id
            )
        preview = maintenance.preview_diagnostics(ids)
        self.assertEqual(preview["coverage"]["legacy"], 2)
        self.assertEqual({entry["proposal"]["run_id"] for entry in preview["manifest"]["entries"]}, set(ids))
