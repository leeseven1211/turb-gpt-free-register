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
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases2_observer12,
)
from tests.storage_support import (
    registration_retry_followups_store_registrationretryfollowupsstoretests_cases2_observer13,
)
from tests.storage_support import registration_parent_lock_observation
from tests.storage_support import registration_followup_facts


class RegistrationRetryFollowupsStoreTestsCases2:
    def test_legacy_child_without_attempt_retains_the_linked_root_dispatch_policy(self):
        api = self.api()
        root = team_registration_records.create_registration_job(
            {
                "email": "followup-1@example.test",
                "email_source": "outlook",
                "account_id": 1,
                "status": "partial_success",
                "job_type": "registration",
            }
        )
        attempt = registration.create_attempt(
            "followup-1@example.test",
            root_job_id=root,
            email_source="outlook",
            driver="protocol_oss_2",
        )
        team_registration_records.update_registration_job(root, {"attempt_id": attempt["id"]})
        child = team_registration_records.create_registration_job(
            {
                "root_job_id": root,
                "parent_job_id": root,
                "email": "followup-1@example.test",
                "email_source": "outlook",
                "account_id": 1,
                "status": "failed",
                "job_type": "registration",
            }
        )
        spec = replace(
            self.spec(1, "codex", source=db.get_job(child)),
            root=db.get_job(root),
            attempt=registration.get_attempt(attempt["id"]),
        )
        reply = api.admit([spec])[child]
        self.assertTrue(reply["accepted"], reply)
        registration_retry_followups_store_dbfacts1.facts_legacy_child_without_attempt_retains_the_linked_root_dispatch_policy_12(
            attempt, reply
        )
        denied = api.admit([spec])[child]
        self.assertFalse(denied["accepted"])
        self.assertIn("废号", denied["error"])

    def test_optional_connection_keeps_followups_and_parent_receipts_in_caller_transaction(self):
        api = self.api()
        spec = self.spec(1, "twofa")
        before_tasks = registration_followup_facts.tasks()
        with self.assertRaisesRegex(RuntimeError, "caller rollback"):
            with registration_followup_facts.admitted_in_caller_transaction(spec) as accepted:
                self.assertTrue(accepted)
                raise RuntimeError("caller rollback")
        self.assertEqual(registration_followup_facts.tasks(), before_tasks)
        self.assertIsNone(db.get_job(spec.source["id"]).get("registration_account_task_id"))

    def test_caller_catching_a_python_error_cannot_commit_half_a_followup_collection(self):
        api = self.api()
        spec = self.spec(1, "plan_check")
        before_tasks, before_runs = registration_followup_facts.tasks(), registration_followup_facts.runs()

        registration_retry_followups_store_dbfacts1.facts_caller_catching_a_python_error_cannot_commit_half_a_followup_collection_14(
            spec
        )
        self.assertEqual(registration_followup_facts.tasks(), before_tasks)
        self.assertEqual(registration_followup_facts.runs(), before_runs)
        self.assertEqual(db.get_account(1)["plan_check_status"], "failed")
        self.assertEqual(db.get_account(2)["note"], "caller transaction survives")

    def test_concurrent_setup_requests_never_append_two_active_runs(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        api = self.api()
        spec = self.spec(1, "twofa")
        gate = Barrier(2)

        def submit():
            gate.wait(timeout=10)
            return api.admit([spec])[spec.source["id"]]

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(submit), pool.submit(submit)]
            replies = [future.result(timeout=20) for future in futures]
        self.assertEqual(sum(reply["accepted"] and not reply["reused"] for reply in replies), 1, replies)
        tasks = [row for row in registration_followup_facts.tasks() if row["task_type"] == "account_setup_retry"]
        self.assertEqual(len(tasks), 1)
        self.assertEqual(
            len([row for row in registration_followup_facts.runs() if row["task_id"] == tasks[0]["id"]]), 1
        )

    def test_concurrent_parent_lock_steps_cannot_split_the_run_and_task_between_requesters(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event, local

        api = self.api()
        spec = self.spec(1, "twofa")
        first_run_locked, second_parent_checked, first_parent_checked = Event(), Event(), Event()
        context, waits = local(), {}

        def submit(role):
            context.role, context.parent_checked = role, False
            return api.admit([spec])[spec.source["id"]]

        try:
            with (
                registration_parent_lock_observation.parent_lock_steps(
                    context, first_run_locked, second_parent_checked, first_parent_checked, waits
                ),
                ThreadPoolExecutor(max_workers=2) as pool,
            ):
                futures = [pool.submit(submit, role) for role in ("first", "second")]
                replies = [future.result(timeout=20) for future in futures]
        finally:
            first_run_locked.set()
            second_parent_checked.set()
            first_parent_checked.set()
        self.assertTrue(waits["second_run"], "first requester did not lock the parent Run")
        self.assertTrue(waits["first_task"], "second requester did not check the parent Task")
        self.assertTrue(waits["second_task"], "first requester did not check the parent Task")
        self.assertEqual(1, sum(reply["accepted"] and not reply["reused"] for reply in replies), replies)
        self.assertEqual(
            1, len([task for task in registration_followup_facts.tasks() if task["task_type"] == "account_setup_retry"])
        )
        self.assertEqual(
            1,
            len([run for run in registration_followup_facts.runs() if run["resource_family"] == "openai_interactive"]),
        )

    def test_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event

        api = self.api()
        spec = self.spec(1, "twofa")
        first = api.admit([spec])[spec.source["id"]]
        registration_retry_followups_store_dbfacts1.facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_15(
            first
        )
        fresh = self.spec(1, "twofa", source=db.get_job(spec.source["id"]))
        task_locked, release_task = Event(), Event()

        def single_retry_lock():
            registration_retry_followups_store_dbfacts1.facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_16(
                first, release_task, task_locked
            )

        with ThreadPoolExecutor(max_workers=1) as pool:
            held = pool.submit(single_retry_lock)
            try:
                self.assertTrue(task_locked.wait(5))
                reply = registration_retry_followups_store_dbfacts1.facts_existing_task_locked_by_single_retry_returns_busy_without_lock_inversion_17(
                    fresh, spec
                )
                self.assertFalse(reply["accepted"])
                self.assertTrue(reply["busy"])
            finally:
                release_task.set()
            held.result(timeout=10)

    def test_busy_parent_run_cannot_wait_back_on_the_locked_account(self):
        self._parent_transition_avoids_lock_inversion(different_existing_parent=False)

    def test_existing_parent_is_prelocked_even_when_source_projection_resolves_another_parent(self):
        self._parent_transition_avoids_lock_inversion(different_existing_parent=True)

    def test_event_failure_rolls_back_task_run_stage_and_registration_reference(self):
        api = self.api()
        specs = [self.spec(1, "plan_check"), self.spec(2, "twofa")]
        before_tasks = registration_followup_facts.tasks()
        before_runs = registration_followup_facts.runs()

        with (
            registration_retry_followups_store_registrationretryfollowupsstoretests_cases2_observer13.observe_fail_event(),
            self.assertRaisesRegex(RuntimeError, "synthetic"),
        ):
            api.admit(specs)
        self.assertEqual(registration_followup_facts.tasks(), before_tasks)
        self.assertEqual(registration_followup_facts.runs(), before_runs)
        self.assertEqual(db.get_account(1)["plan_check_status"], "failed")
        self.assertIsNone(db.get_job(specs[1].source["id"]).get("registration_account_task_id"))

    def test_same_account_different_sources_preserves_request_order_and_returns_busy(self):
        api = self.api()
        first = self.spec(1, "codex")
        second = self.spec(1, "twofa")
        replies = api.admit([first, second])
        self.assertTrue(replies[first.source["id"]]["accepted"])
        self.assertFalse(replies[second.source["id"]]["accepted"])
        self.assertTrue(replies[second.source["id"]]["busy"])

    def test_prepare_qualifies_all_sources_without_reserving_or_writing_a_followup(self):
        api = self.api()
        specs = [self.spec(1, "plan_check"), self.spec(1, "codex"), self.spec(2, "twofa")]
        before = registration_followup_facts.snapshot()
        account = db.get_account(1)
        observed_21_1, observed_21_2, observed_21_4 = (
            registration_retry_followups_store_dbfacts1.facts_prepare_qualifies_all_sources_without_reserving_or_writing_a_followup_21(
                specs
            )
        )
        self.assertEqual([spec.source["id"] for spec in specs], observed_21_1)
        self.assertTrue(observed_21_2)
        self.assertEqual({}, observed_21_4)
        self.assertEqual(account, db.get_account(1))
        self.assertEqual(before, registration_followup_facts.snapshot())
        self.assertIsNone(db.get_job(specs[2].source["id"]).get("registration_account_task_id"))

    def test_commit_only_selected_prepared_sources_and_keeps_stage_claims_for_winners(self):
        api = self.api()
        first, second = self.spec(1, "plan_check"), self.spec(1, "codex")
        replies = registration_retry_followups_store_dbfacts2.facts_commit_only_selected_prepared_sources_and_keeps_stage_claims_for_winners_22(
            first, second
        )
        self.assertNotIn(first.source["id"], replies)
        self.assertTrue(replies[second.source["id"]]["accepted"])
        self.assertEqual("failed", db.get_account(1)["plan_check_status"])
        self.assertFalse(any(task["task_type"] == "plan_check" for task in registration_followup_facts.tasks()))
        self.assertEqual(
            1, len([task for task in registration_followup_facts.tasks() if task["task_type"] == "codex_retry"])
        )

    def test_prepare_reuse_defers_missing_parent_and_registration_reference_repairs_to_commit(self):
        api = self.api()
        original = self.spec(1, "twofa")
        first = api.admit([original])[original.source["id"]]
        registration_retry_followups_store_dbfacts2.facts_prepare_reuse_defers_missing_parent_and_registration_reference_repairs_to_commit_23(
            first
        )
        team_registration_records.update_registration_job(original.source["id"], {"registration_account_task_id": None})
        fresh = self.spec(1, "twofa", source=db.get_job(original.source["id"]))
        observed_24_0, observed_24_1, observed_24_2, replies = (
            registration_retry_followups_store_dbfacts2.facts_prepare_reuse_defers_missing_parent_and_registration_reference_repairs_to_commit_24(
                first, fresh
            )
        )
        self.assertTrue(observed_24_0)
        self.assertIsNone(observed_24_1)
        self.assertIsNone(observed_24_2)
        self.assertTrue(replies[fresh.source["id"]]["reused"])
        self.assertEqual(first["task_id"], db.get_job(fresh.source["id"])["registration_account_task_id"])
        repaired = {task["id"]: task for task in registration_followup_facts.tasks()}[first["task_id"]]
        self.assertIsNotNone(repaired["parent_task_id"])

    def test_prepare_with_frozen_parent_context_rejects_a_new_unlocked_parent(self):
        from psycopg.errors import SerializationFailure

        api = self.api()
        spec = self.spec(1, "twofa")
        failure = registration_followup_facts.prepare_without_locked_parent(spec)
        with self.assertRaises(SerializationFailure):
            if failure is not None:
                raise failure
        self.assertFalse(
            any(task["task_type"] == "account_setup_retry" for task in registration_followup_facts.tasks())
        )
