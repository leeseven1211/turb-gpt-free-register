"""历史收码诊断更正不得改写执行状态、恢复事实和旧审计。"""

from __future__ import annotations


from core.storage import registration
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import registration_diagnostic_correction_scenario
from tests.storage.registration_diagnostic_correction_registrationdiagnosticcorrectiontests_cases1 import (
    RegistrationDiagnosticCorrectionTestsCases1,
)
from tests.storage.registration_diagnostic_correction_registrationdiagnosticcorrectiontests_cases2 import (
    RegistrationDiagnosticCorrectionTestsCases2,
)


class RegistrationDiagnosticCorrectionTests(
    RegistrationDiagnosticCorrectionTestsCases1, RegistrationDiagnosticCorrectionTestsCases2, PostgresTestCase
):
    def setUp(self):
        registration.reset_ready()
        registration.init()
        self.diagnostics = {
            "operation": "mailbox_wait",
            "failure_kind": "no_mail",
            "failure_stage": "email_otp",
            "last_confirmed_stage": "password",
            "otp_received": False,
            "profile_confirmed": False,
        }
        self.evidence = {
            "source": "verified_task_log",
            "event_type": "mailbox_timeout",
            "wait_seconds": 120,
        }

    def _fixture(self, *, status="failed", cause="protocol_failure_evidence_missing"):
        message = "request_unknown: 协议失败未保留足够请求证据，无法确认具体原因"
        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "diagnostic-correction",
                "email": "fixture@example.test",
                "job_type": "registration",
                "status": "failed",
                "error_message": message,
                "completed_at": "2026-11-03T15:06:36+00:00",
                "duration_ms": 142000,
                "progress_stage": "complete",
                "log_file": "保留原日志路径",
                "progress_steps": {
                    "email_otp": {
                        "state": "failed",
                        "detail": message,
                        "duration_ms": 120000,
                        "started_at": "2026-11-03T15:04:36+00:00",
                        "completed_at": "2026-11-03T15:06:36+00:00",
                        "transitions": [{"state": "failed", "detail": "原始历史消息"}],
                    }
                },
            }
        )
        attempt = registration.ensure_attempt_for_job(job_id)
        run = registration.start_run(
            attempt["id"],
            job_id=job_id,
            execution_id="保留执行标识",
            initial_status=status,
            historical=True,
            started_at="2026-11-03T15:04:14+00:00",
            completed_at=None if status == "running" else "2026-11-03T15:06:36+00:00",
            error_code="request_unknown",
            error_message=message,
            result_summary={
                "cause_code": cause,
                "outcome": "request_unknown",
                "register_response_confirmed": True,
                "retained_fact": "原值",
            },
        )
        registration_diagnostic_correction_scenario._fixture_database_5(attempt)
        from core.operation_task_store import sync_registration_job

        sync_registration_job(job_id)
        return job_id, attempt["id"], run["id"]

    def _snapshot(self, job_id, attempt_id, run_id):
        return registration_diagnostic_correction_scenario._snapshot_database_1(attempt_id, job_id, run_id)

    def _correct(self, run_id, **kwargs):
        correct = getattr(registration, "correct_run_failure_diagnostics", None)
        self.assertTrue(callable(correct), "缺少只更正历史诊断的业务存储方法")
        return correct(
            run_id,
            registration_diagnostics=kwargs.get("diagnostics", self.diagnostics),
            evidence=kwargs.get("evidence", self.evidence),
        )
