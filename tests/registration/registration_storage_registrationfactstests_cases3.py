"""按场景拆分的回归用例；由原测试类组合并收集。"""

from __future__ import annotations
import json
import unittest
from core import db
from core.storage.operations import store as operation
from core.storage import registration
from core.auth.browser.browser_submission import (
    BrowserSubmissionReceipt,
    record_browser_submission_fact,
    unresolved_submission_ids,
)
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_storage_dbfacts1


class RegistrationFactsTestsCases3:
    def test_backfill_and_verify_are_idempotent(self):
        self._job("one@example.test")
        self._job("two@example.test")
        first = registration.backfill(apply=True)
        second = registration.backfill(apply=True)
        self.assertEqual(first["jobs"], 2)
        self.assertEqual(second["attempts"], 0)
        self.assertEqual(second["runs"], 0)
        verified = registration.verify()
        self.assertTrue(verified["ok"], verified)

    def test_legacy_registered_checkpoint_is_mapped_and_audited_once(self):
        attempt = registration.create_attempt("legacy-registered@example.test")
        attempt_id = int(attempt["id"])
        registration_storage_dbfacts1.facts_legacy_registered_checkpoint_is_mapped_and_audited_once_5(attempt_id)

        registration.reset_ready()
        registration.init()
        migrated = registration.get_attempt(attempt_id)
        self.assertEqual("core_persisted", migrated["checkpoint"])
        self.assertEqual("confirmed", migrated["remote_identity_state"])
        self.assertEqual("confirmed", migrated["remote_account_state"])
        self.assertEqual("persisted", migrated["local_account_state"])
        self.assertEqual("registered", migrated["data"]["legacy_registration_checkpoint"])
        self.assertEqual("core_persisted", migrated["data"]["checkpoint_migration"]["to"])
        events = registration.events(attempt_id)
        self.assertEqual(1, len([event for event in events if event["event_type"] == "checkpoint_migrated"]))

        registration.reset_ready()
        registration.init()
        events_again = registration.events(attempt_id)
        self.assertEqual(len(events), len(events_again))
        self.assertEqual(0, registration.verify()["checks"]["legacy_registered_checkpoints"])

    def test_legacy_unknown_defaults_normalize_without_rewinding_checkpoint(self):
        pending = registration.create_attempt("legacy-pending@example.test")
        advanced = registration.create_attempt("legacy-advanced@example.test")
        registration.advance_checkpoint(int(advanced["id"]), "account_confirmed")
        registration_storage_dbfacts1.facts_legacy_unknown_defaults_normalize_without_rewinding_checkpoint_6(
            advanced, pending
        )
        registration.reset_ready()
        registration.init()
        normalized = registration.get_attempt(int(pending["id"]))
        self.assertEqual("account_request_started", normalized["checkpoint"])
        self.assertEqual("confirmed", normalized["remote_identity_state"])
        self.assertEqual("request_unknown", normalized["remote_account_state"])
        self.assertEqual("none", normalized["local_account_state"])
        preserved = registration.get_attempt(int(advanced["id"]))
        self.assertEqual("account_confirmed", preserved["checkpoint"])

    def test_historical_child_jobs_get_unique_runs_and_stale_active_runs_reconcile(self):
        root_id = self._job("historical-root@example.test")
        child_ids = [
            team_registration_records.create_registration_job(
                {
                    "job_uuid": f"historical-child-{index}",
                    "email": "historical-root@example.test",
                    "status": "failed",
                    "job_type": "registration_resume",
                    "root_job_id": root_id,
                    "parent_job_id": root_id,
                }
            )
            for index in range(32)
        ]
        registration.create_attempt("historical-root@example.test", root_job_id=root_id)
        first = registration.backfill(apply=True)
        self.assertEqual(33, first["runs"])
        self.assertEqual(0, registration.verify()["checks"]["jobs_without_run"])
        attempt = registration.get_attempt_by_job(root_id)
        runs = registration.list_runs(int(attempt["id"]), limit=100)
        self.assertEqual(33, len(runs))
        self.assertEqual(33, len({int(run["job_id"]) for run in runs}))
        self.assertEqual("queued", next(run for run in runs if int(run["job_id"]) == root_id)["status"])

        # Reproduce a stale queued child after the worker has released the root.
        root_run = next(run for run in runs if int(run["job_id"]) == root_id)
        registration.finish_run(int(root_run["id"]), status="success")
        child_run = next(run for run in runs if int(run["job_id"]) == child_ids[0])
        registration_storage_dbfacts1.facts_historical_child_jobs_get_unique_runs_and_stale_active_runs_reconcile_7(
            child_run
        )
        team_registration_records.update_registration_job(root_id, {"status": "success"})
        second = registration.backfill(apply=True)
        self.assertEqual(0, second["runs"])
        self.assertEqual("failed", registration.get_run(int(child_run["id"]))["status"])
        verified = registration.verify()
        self.assertTrue(verified["ok"], verified)
        self.assertEqual(0, verified["checks"]["terminal_jobs_with_active_run"])

    def test_operation_projection_emits_legal_checkpoint_and_preserves_legacy_value(self):
        account_id = team_registration_records.create_account(
            {
                "email": "runtime-registered@example.test",
                "access_token": "token-1",
                "extra_json": json.dumps({"registration_checkpoint": "registered"}),
            }
        )
        job_id = self._job("runtime-registered@example.test")
        team_registration_records.update_registration_job(job_id, {"account_id": account_id, "status": "success"})
        operation.reset_ready()
        operation.sync_registration_job(job_id)
        attempt = registration.get_attempt_by_job(job_id)
        self.assertEqual("core_persisted", attempt["checkpoint"])
        self.assertEqual("registered", attempt["data"]["legacy_registration_checkpoint"])
        self.assertEqual(0, registration.verify()["checks"]["invalid_checkpoints"])

    def test_legacy_job_update_preserves_deactivated_attempt_without_account(self):
        job = db.create_job("outlook")
        attempt_id = int(job["attempt_id"])
        registration.advance_checkpoint(
            attempt_id,
            "failed",
            remote_identity_state="confirmed",
            remote_account_state="confirmed",
            local_account_state="none",
            target_status="deactivated",
        )

        self.assertIsNone(db.get_job(int(job["id"])).get("account_id"))
        db.update_job(int(job["id"]), status="failed", error="账号已明确永久失效")

        attempt = registration.get_attempt(attempt_id)
        task = operation.find_task_by_source("registration_chains", f"{job['id']}:registration")
        self.assertEqual("deactivated", attempt["target_status"])
        self.assertEqual("deactivated", task["target_status"])
        self.assertEqual([], task["next_actions"])
