"""历史领域来源指纹只涵盖适配器实际采用的旧证据。"""

import os
from unittest.mock import patch

import pytest

from core.storage.operations import diagnostics
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import diagnostic_domain_sources_database_facts1
from tests.storage_support import diagnostic_domain_sources_transaction_facts1
from tests.storage_support import diagnostic_domain_sources_transaction_facts1_more


@pytest.mark.parametrize(
    "fields",
    [
        ("setup_step_results", "route_failure", "response_observed", "step_instance_id"),
        ("country_failures", "promotion_query_history", "plan_http_status", "token_expired"),
        ("child_tasks", "reasons", "sub2api_sync", "refresh_queued"),
        ("item_results", "archive_error_code", "archive_failed_count"),
        ("reason_groups", "join_request_id", "duplicate_count", "item_pages"),
        ("registration_recovery_audit", "current_password_not_submitted", "core_persisted"),
    ],
)
def test_basis_covers_each_domain_without_reading_secrets(fields):
    sql = diagnostics.diagnostic_basis_sql(run_alias="r")
    for field in fields:
        assert f'"{field}"' in sql or f"'{field}'" in sql
    for secret in ("totp_secret", "access_token", "refresh_token", "file_path", "private_context"):
        assert f"'{secret}'" not in sql and f'"{secret}"' not in sql


def test_event_reader_and_token_use_the_same_domain_projection():
    sql = diagnostics._event_detail_sql('"e"')
    for field in ("ok", "error", "http_status", "token_expired", "submission", "local_result"):
        assert f"'{field}'" in sql
    assert sql in diagnostics.diagnostic_event_token_sql(event_alias="e")


class DomainSourceProjectionTests(PostgresTestCase):
    def project(self, value):
        return diagnostic_domain_sources_transaction_facts1.project_facts_1(value)

    def test_each_domain_keeps_its_evidence_and_skips_nested_credentials(self):
        value = {
            "setup_step_results": [
                {
                    "step": "twofa",
                    "run_id": 3,
                    "result": {"stage": "twofa", "route_failure": {"operation": "mfa_activate", "request_id": "req"}},
                }
            ],
            "country_failures": [{"country": "PL", "code": "timeout"}],
            "reasons": {"timeout": 2},
            "child_tasks": [{"run_id": 3, "status": "failed"}],
            "item_results": [[{"archive_error_code": "archive_failed"}]],
            "reason_groups": [{"reason_code": "timeout", "count": 2}],
            "registration_diagnostics": {"http_status": 429, "auth_error": {"code": "example"}},
        }
        projected = self.project(value)
        paths = {tuple(path): field for path, field in projected["domain_inputs"]}
        self.assertEqual(paths[("setup_step_results", "0", "result", "route_failure", "request_id")], "req")
        self.assertEqual(paths[("country_failures", "0", "country")], "PL")
        self.assertEqual(paths[("reasons", "timeout")], 2)
        self.assertEqual(paths[("child_tasks", "0", "run_id")], 3)
        self.assertEqual(paths[("item_results", "0", "0", "archive_error_code")], "archive_failed")
        self.assertEqual(paths[("reason_groups", "0", "count")], 2)
        self.assertEqual(paths[("registration_diagnostics", "auth_error", "code")], "example")
        value["setup_step_results"][0]["result"]["password"] = "private"
        value["item_results"][0][0]["access_token"] = "private"
        self.assertEqual(self.project(value), projected)
        self.assertEqual(self.project({"password": "private", "unused": {"other": 1}}), {})


class DomainSourceFreshnessTests(PostgresTestCase):
    def setUp(self):
        from core import account_task_store
        from core.storage.operations import store

        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        store.reset_ready()
        store.init()

    def seed_run(self):
        return diagnostic_domain_sources_transaction_facts1.seed_run_facts_2()

    def token(self, run_id):
        return diagnostic_domain_sources_transaction_facts1.token_facts_3(run_id)

    def materialize(self, run_id, observation=None):
        proposal, result = diagnostic_domain_sources_transaction_facts1.materialize_facts_4(observation, run_id)
        self.assertEqual(result["status"], "applied")
        return proposal

    def assert_saved_snapshot(self, run_id, snapshot):
        from core.storage.operations import store

        current = store.get_task(snapshot["task_id"])
        self.assertEqual(current["diagnostic_state"], "ready")
        for field in ("diagnostic", "diagnostic_revision"):
            self.assertEqual(current[field], snapshot[field], field)
        persisted = store.get_run(run_id)
        for field in ("diagnostic", "diagnostic_revision", "diagnostic_updated_at"):
            self.assertEqual(persisted[field], snapshot[field], field)

    def test_event_scope_changes_keep_snapshot_and_invalidate_maintenance_evidence(self):
        from core.storage.operations import store

        run_id = self.seed_run()
        task_id = store.get_run(run_id)["task_id"]
        event_id = diagnostic_domain_sources_transaction_facts1.event_scope_changes_keep_snapshot_and_invalidate_maintenance_evidence_facts_5(
            run_id, task_id
        )
        proposal = self.materialize(
            run_id,
            {
                "primary": {
                    "reason_code": "internal.storage",
                    "evidence": {"source": "failure_event", "refs": [{"kind": "event", "event_id": str(event_id)}]},
                }
            },
        )
        original = proposal["expected_evidence_tokens"]
        self.assertEqual(len(original), 1)
        snapshot = store.get_run(run_id)
        self.assertEqual(store.get_task(task_id)["diagnostic_state"], "ready")
        for detail in (
            {"scope": {"child_run_id": 999}},
            {"request_diagnostics": {"scope": {"relation": "historical", "run_id": 999}}},
        ):
            with self.subTest(detail=detail):
                read = diagnostic_domain_sources_database_facts1.event_scope_changes_keep_snapshot_and_invalidate_maintenance_evidence_facts_1(
                    detail, event_id
                )
                for key, value in detail.items():
                    self.assertEqual(read["detail"][key], value)
                self.assertNotIn(read["token"], original)
                self.assert_saved_snapshot(run_id, snapshot)

    def test_adopted_summary_changes_token_without_changing_saved_snapshot(self):
        from core.storage.operations import store

        run_id = self.seed_run()
        baseline = {"setup_step_results": [{"step": "twofa", "result": {}}]}
        diagnostic_domain_sources_transaction_facts1_more.adopted_summary_changes_token_without_changing_saved_snapshot_facts_1(
            baseline, run_id
        )
        original = self.token(run_id)
        self.materialize(run_id)
        snapshot = store.get_run(run_id)
        task_id = store.get_run(run_id)["task_id"]
        self.assertEqual(store.get_task(task_id)["diagnostic_state"], "ready")
        values = [
            {"registration_diagnostics": {"request_id": "different-request"}},
            {"step_results": {"twofa": {"scope": {"run_id": 999}}}},
            {"setup_step_results": [{"step": "twofa", "scope": {"relation": "historical"}, "result": {}}]},
            {"setup_step_results": [{"step": "twofa", "child_run_id": 999, "result": {}}]},
            {"scope": {"child_execution_id": "child"}},
            {"error_info": {"scope": {"run_id": 999}}},
            {"request_diagnostics": {"scope": {"relation": "historical"}}},
            {"blocked": [{"step": "refresh_at", "reason_code": "token_missing"}]},
            *(
                {key: ["twofa"]}
                for key in (
                    "required_steps",
                    "planned_steps",
                    "completed_steps",
                    "pending_steps",
                    "awaiting_steps",
                    "continuation_steps",
                )
            ),
        ]
        for value in values:
            with self.subTest(value=value):
                diagnostic_domain_sources_transaction_facts1.adopted_summary_changes_token_without_changing_saved_snapshot_facts_6(
                    baseline, run_id, value
                )
                self.assertNotEqual(self.token(run_id), original)
                self.assert_saved_snapshot(run_id, snapshot)
        diagnostic_domain_sources_database_facts1.adopted_summary_changes_token_without_changing_saved_snapshot_facts_2(
            baseline, run_id
        )
        self.assertEqual(self.token(run_id), original)
        self.assert_saved_snapshot(run_id, snapshot)

    def test_job_identity_changes_token_without_changing_saved_snapshot(self):
        from core.operations.diagnostics.adapters.registration import historical_observation
        from core.storage.operations import store

        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "source-job-identity",
                "status": "failed",
                "job_type": "registration",
                "created_at": "2026-10-08T12:00:00Z",
                "updated_at": "2026-10-08T12:02:00Z",
                "completed_at": "2026-10-08T12:02:00Z",
                "error_message": "旧注册摘要",
            }
        )
        store.sync_registration_job(job_id)
        summary = {"cause_code": "registration_checkpoint_failed", "job_id": job_id}
        run_id = diagnostic_domain_sources_transaction_facts1.job_identity_changes_token_without_changing_saved_snapshot_facts_7(
            job_id, summary
        )
        run = store.get_run(run_id)
        observed = historical_observation(run)
        self.assertEqual(observed["primary"]["reason_code"], "registration_checkpoint_failed")
        original = self.token(run_id)
        self.materialize(run_id, observed)
        snapshot = store.get_run(run_id)
        self.assertEqual(store.get_task(run["task_id"])["diagnostic_state"], "ready")
        diagnostic_domain_sources_database_facts1.job_identity_changes_token_without_changing_saved_snapshot_facts_3(
            job_id, run_id, summary
        )
        self.assertIsNone(historical_observation(store.get_run(run_id)))
        self.assertNotEqual(self.token(run_id), original)
        self.assert_saved_snapshot(run_id, snapshot)

    def test_registration_archive_changes_token_without_changing_saved_snapshot(self):
        from core.storage import registration
        from core.storage.operations import store

        registration.reset_ready()
        registration.init()
        for marked in (False, True):
            with self.subTest(marked=marked):
                job_id = record_fixtures.create_registration_job(
                    {
                        "job_uuid": f"source-registration-{marked}",
                        "status": "failed",
                        "job_type": "registration",
                        "created_at": "2026-10-08T12:00:00Z",
                        "updated_at": "2026-10-08T12:02:00Z",
                        "completed_at": "2026-10-08T12:02:00Z",
                        "error_message": "旧注册摘要",
                    }
                )
                store.sync_registration_job(job_id)
                job = record_fixtures.snapshot_registration_job(job_id)
                archived = registration.start_run(
                    job["attempt_id"],
                    job_id=job_id,
                    action_type="registration",
                    execution_id=f"source-registration-execution-{marked}",
                    initial_status="running",
                )
                summary = {
                    "cause_code": "protocol_post_otp_transport_failed",
                    "registration_diagnostics": {"operation": "otp_validate", "http_status": 403},
                }
                if marked:
                    summary["registration_diagnostic_source"] = {"version": 1, "driver": "roxy", "digest": "fixed"}
                registration.finish_run(archived["id"], status="failed", result_summary=summary)
                run_id = diagnostic_domain_sources_transaction_facts1.registration_archive_changes_token_without_changing_saved_snapshot_facts_8(
                    job_id
                )
                original = self.token(run_id)
                self.materialize(run_id)
                snapshot = store.get_run(run_id)
                task_id = store.get_run(run_id)["task_id"]
                self.assertEqual(store.get_task(task_id)["diagnostic_state"], "ready")
                for extra in (
                    {"scope": {"execution_id": "foreign"}},
                    {"operation": "profile_submit"},
                    {"scope": {"operation": "profile_submit"}},
                    {"registration_diagnostics": {**summary["registration_diagnostics"], "request_id": "foreign"}},
                    {"registration_diagnostics": {**summary["registration_diagnostics"], "route_attempt_no": 2}},
                    {"route_failure": {"scope": {"relation": "historical"}}},
                ):
                    with self.subTest(extra=extra):
                        diagnostic_domain_sources_database_facts1.registration_archive_changes_token_without_changing_saved_snapshot_facts_4(
                            archived, extra, summary
                        )
                        self.assertNotEqual(self.token(run_id), original)
                        self.assert_saved_snapshot(run_id, snapshot)
