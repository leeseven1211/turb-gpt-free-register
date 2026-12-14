"""按场景拆分的回归用例；由原测试类组合并收集。"""

from __future__ import annotations
import importlib
import importlib.util
import json
import threading
from dataclasses import replace
from unittest.mock import patch
from core import db
from core.storage import registration
from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_retry_followups_store_dbfacts1
from tests.storage_support import registration_retry_followups_store_dbfacts2
from tests.storage_support import registration_followup_facts
from tests.registration.registration_followup_identity_cases import RegistrationFollowupIdentityCases


class RegistrationRetryFollowupsStoreTestsCases1(RegistrationFollowupIdentityCases):
    def test_mixed_followups_keep_parent_identity_and_atomic_business_projections(self):
        api = self.api()
        team_registration_records.update_account(
            2, {"codex_credential_state": "valid", "codex_status": "success", "updated_at": "2026-01-01T00:00:00"}
        )
        specs = [self.spec(1, "plan_check"), self.spec(2, "codex"), self.spec(3, "twofa")]
        replies = api.admit(specs)
        self.assertTrue(all(reply["accepted"] for reply in replies.values()), replies)
        tasks = {task["id"]: task for task in registration_followup_facts.tasks()}
        for spec in specs:
            reply = replies[spec.source["id"]]
            task = tasks[reply["task_id"]]
            run = store.get_run(reply["run_id"])
            self.assertEqual(task["account_id"], spec.account["id"])
            self.assertEqual(run["status"], "queued")
            self.assertNotIn("private_connection_secret", run["data"]["config_snapshot"])
            self.assertNotIn("private-at", str(task["data"]) + str(run["data"]))
            if spec.action == "plan_check":
                self.assertIsNone(task["parent_task_id"])
            else:
                parent = store.find_task_by_source("registration_jobs", str(spec.source["id"]))
                self.assertEqual(task["parent_task_id"], parent["id"])
                self.assertEqual(task["root_task_id"], parent["root_task_id"])
        plan = db.get_account(1)
        self.assertEqual(plan["plan_check_status"], "queued")
        self.assertEqual(plan["plan_check_trigger"], "registration_retry_plan_check")
        codex = db.get_account(2)
        self.assertEqual((codex["codex_status"], codex["codex_execution_status"]), ("success", "queued"))
        self.assertEqual(codex["codex_active_run_id"], replies[specs[1].source["id"]]["run_id"])
        self.assertNotEqual(codex["updated_at"], "2026-01-01T00:00:00")
        setup_reply = replies[specs[2].source["id"]]
        self.assertEqual(db.get_job(specs[2].source["id"])["registration_account_task_id"], setup_reply["task_id"])

    def test_setup_reuses_compatible_active_run_then_appends_to_the_same_terminal_task(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        fresh = self.spec(1, "twofa", source=db.get_job(spec.source["id"]))
        reused = api.admit([fresh])[spec.source["id"]]
        self.assertTrue(reused["reused"])
        self.assertEqual((reused["task_id"], reused["run_id"]), (first["task_id"], first["run_id"]))
        registration_retry_followups_store_dbfacts1.facts_setup_reuses_compatible_active_run_then_appends_to_the_same_terminal_task_3(
            first
        )
        next_spec = self.spec(
            1,
            "twofa",
            source=db.get_job(spec.source["id"]),
            data={"steps": ["password"], "source_job_id": spec.source["id"]},
        )
        appended = api.admit([next_spec])[spec.source["id"]]
        self.assertTrue(appended["accepted"])
        self.assertFalse(appended["reused"])
        self.assertEqual(appended["task_id"], first["task_id"])
        run = store.get_run(appended["run_id"])
        self.assertEqual(run["run_no"], 2)
        self.assertEqual(run["data"]["prior_only"], "kept")
        self.assertEqual(run["data"]["steps"], ["password"])
        self.assertNotIn("remote_intent", run["data"])
        self.assertNotIn("remote_receipt", run["data"])

    def test_initial_parent_link_does_not_rewrite_the_original_registration_run(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        parent = store.find_task_by_source("registration_jobs", str(spec.source["id"]))
        before = {row["id"]: row for row in registration_followup_facts.tasks()}[parent["id"]]
        reply = api.admit([spec])[spec.source["id"]]
        self.assertTrue(reply["accepted"])
        after = {row["id"]: row for row in registration_followup_facts.tasks()}[parent["id"]]
        self.assertEqual((after["status"], after["last_run_id"]), (before["status"], before["last_run_id"]))

    def test_reused_setup_without_parent_repairs_its_link_and_waiting_parent(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_reused_setup_without_parent_repairs_its_link_and_waiting_parent_4(
            first
        )
        fresh = self.spec(1, "twofa", source=db.get_job(spec.source["id"]))
        reused = api.admit([fresh])[spec.source["id"]]
        self.assertTrue(reused["reused"])
        parent = store.find_task_by_source("registration_jobs", str(spec.source["id"]))
        task = {row["id"]: row for row in registration_followup_facts.tasks()}[reused["task_id"]]
        self.assertEqual(task["parent_task_id"], parent["id"])
        self.assertEqual(task["root_task_id"], parent["root_task_id"])
        self.assertEqual(
            {row["id"]: row for row in registration_followup_facts.tasks()}[parent["id"]]["status"], "waiting"
        )

    def test_setup_does_not_switch_an_active_driver_or_country(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        incompatible = self.spec(
            1,
            "twofa",
            source=db.get_job(spec.source["id"]),
            snapshot={"password_driver": "roxy", "twofa_driver": "browser"},
        )
        reply = api.admit([incompatible])[spec.source["id"]]
        self.assertFalse(reply["accepted"])
        self.assertIn("驱动", reply["error"])
        runs = [row for row in registration_followup_facts.runs() if row["task_id"] == first["task_id"]]
        self.assertEqual(len(runs), 1)

    def test_terminal_setup_task_deactivation_still_blocks_appending_a_new_run(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_terminal_setup_task_deactivation_still_blocks_appending_a_new_run_5(
            first
        )
        reply = api.admit([self.spec(1, "twofa", source=db.get_job(spec.source["id"]))])[spec.source["id"]]
        self.assertFalse(reply["accepted"])
        self.assertIn("废号", reply["error"])
        self.assertEqual(
            len([row for row in registration_followup_facts.runs() if row["task_id"] == first["task_id"]]), 1
        )

    def test_fresh_followup_keeps_the_existing_waiting_coordinator_admission_policy(self):
        api = self.api()
        spec = self.spec(1, "codex")
        coordinator = store.create_runtime_task(
            task_type="fixture_coordinator",
            account_id=1,
            email="followup-1@example.test",
            resource_family="openai_interactive",
        )
        registration_retry_followups_store_dbfacts1.facts_fresh_followup_keeps_the_existing_waiting_coordinator_admission_policy_6(
            coordinator
        )
        reply = api.admit([spec])[spec.source["id"]]
        self.assertTrue(reply["accepted"], reply)
        self.assertNotEqual(reply["task_id"], coordinator["id"])

    def test_stopping_setup_is_busy_and_cannot_be_reported_as_a_reused_run(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_stopping_setup_is_busy_and_cannot_be_reported_as_a_reused_run_7(
            first
        )
        reply = api.admit([self.spec(1, "twofa", source=db.get_job(spec.source["id"]))])[spec.source["id"]]
        self.assertFalse(reply["accepted"])
        self.assertFalse(reply["reused"])
        self.assertTrue(reply["busy"])

    def test_active_setup_run_is_reused_when_its_task_projection_has_not_caught_up(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_active_setup_run_is_reused_when_its_task_projection_has_not_caught_up_8(
            first
        )
        reply = api.admit([self.spec(1, "twofa", source=db.get_job(spec.source["id"]))])[spec.source["id"]]
        self.assertTrue(reply["accepted"], reply)
        self.assertTrue(reply["reused"])
        self.assertEqual(reply["run_id"], first["run_id"])

    def test_older_waiting_run_remains_current_when_a_later_historical_run_failed(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_older_waiting_run_remains_current_when_a_later_historical_run_failed_9(
            first
        )
        reply = api.admit([self.spec(1, "twofa", source=db.get_job(spec.source["id"]))])[spec.source["id"]]
        self.assertTrue(reply["accepted"], reply)
        self.assertTrue(reply["reused"])
        self.assertEqual(reply["run_id"], first["run_id"])
        self.assertEqual(
            len([row for row in registration_followup_facts.runs() if row["task_id"] == first["task_id"]]), 2
        )

    def test_changed_identity_missing_token_and_busy_only_reject_the_affected_source(self):
        api = self.api()
        changed = self.spec(1, "twofa")
        tokenless = self.spec(2, "plan_check")
        busy = self.spec(3, "codex")
        eligible = self.spec(4, "plan_check")
        team_registration_records.update_account(1, {"email": "changed@example.test"})
        team_registration_records.update_account(2, {"access_token": ""})
        store.create_runtime_task(
            task_type="fixture", account_id=3, email="followup-3@example.test", resource_family="openai_interactive"
        )
        replies = api.admit([changed, tokenless, busy, eligible])
        self.assertFalse(replies[changed.source["id"]]["accepted"])
        self.assertFalse(replies[tokenless.source["id"]]["accepted"])
        self.assertTrue(replies[busy.source["id"]]["busy"])
        active = [row for row in registration_followup_facts.runs() if row["account_id"] == 3][0]
        self.assertEqual(replies[busy.source["id"]]["task_id"], active["task_id"])
        self.assertEqual(replies[busy.source["id"]]["run_id"], active["id"])
        self.assertTrue(replies[eligible.source["id"]]["accepted"])
        self.assertEqual(db.get_account(2)["plan_check_status"], "failed")

    def test_plan_stage_claim_failure_does_not_create_a_task_or_change_the_account(self):
        api = self.api()
        team_registration_records.update_account(
            1, {"plan_check_status": "queued", "plan_check_queued_at": "2099-01-01T00:00:00"}
        )
        spec = self.spec(1, "plan_check")
        before = db.get_account(1)
        task_count = len(registration_followup_facts.tasks())
        reply = api.admit([spec])[spec.source["id"]]
        self.assertTrue(reply["busy"])
        self.assertFalse(reply["accepted"])
        self.assertEqual(db.get_account(1), before)
        self.assertEqual(len(registration_followup_facts.tasks()), task_count)

    def test_stage_busy_source_does_not_prevent_a_later_different_followup_for_the_account(self):
        api = self.api()
        team_registration_records.update_account(
            1, {"plan_check_status": "queued", "plan_check_queued_at": "2099-01-01T00:00:00"}
        )
        first = self.spec(1, "plan_check")
        second = self.spec(1, "codex")
        replies = api.admit([first, second])
        self.assertTrue(replies[first.source["id"]]["busy"])
        self.assertTrue(replies[second.source["id"]]["accepted"], replies)

    def test_linked_attempt_deactivated_after_planning_never_creates_postprocessing(self):
        api = self.api()
        spec = self.spec(1, "codex")
        attempt = registration.create_attempt(
            "followup-1@example.test",
            root_job_id=spec.source["id"],
            email_source="outlook",
            driver="protocol_oss_2",
        )
        team_registration_records.update_registration_job(spec.source["id"], {"attempt_id": attempt["id"]})
        spec = replace(spec, source=db.get_job(spec.source["id"]))
        registration_retry_followups_store_dbfacts1.facts_linked_attempt_deactivated_after_planning_never_creates_postprocessing_10(
            attempt
        )
        task_count = len(registration_followup_facts.tasks())
        reply = api.admit([spec])[spec.source["id"]]
        self.assertFalse(reply["accepted"])
        self.assertIn("废号", reply["error"])
        self.assertEqual(len(registration_followup_facts.tasks()), task_count)
