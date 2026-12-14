"""Real PostgreSQL concurrency contracts for the opt-in plan-check freeze.

The INSERT gate only schedules two real database sessions. It never changes
the production eligibility query, receipts, or transaction isolation level.
"""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
import threading
import time
import uuid
from unittest.mock import patch

from tests.storage_support import plan_freeze_sessions as sessions
from core.storage.operations import bulk_common as common, bulk_selections
from tests.bulk import test_plan_check_preflight_policy as policy_tests
from tests.support_pg import PostgresTestCase
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class PlanCheckPreflightConcurrencyTests(PostgresTestCase):
    # Import the module, not its TestCase class: unittest must not discover and
    # rerun the separate policy suite when it loads this module.
    account = policy_tests.PlanCheckPreflightPolicyTests.account
    selection = policy_tests.PlanCheckPreflightPolicyTests.selection
    freeze = policy_tests.PlanCheckPreflightPolicyTests.freeze
    rows = policy_tests.PlanCheckPreflightPolicyTests.rows

    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()


    @contextmanager
    def insert_gate(self, selection_id):
        with sessions.insert_gate(selection_id) as gate:
            def release():
                if gate.held:
                    self.assertTrue(gate.release())
            try:
                yield gate, gate.key, release
            finally:
                if gate.held:
                    gate.prepare_release_after_failure()
                    release()

    @contextmanager
    def freeze_workers(self, selected):
        with sessions.freeze_workers(selected, self.freeze) as workers:
            def start():
                state = workers.start()
                self.assertTrue(state["started"].wait(8), "freeze did not open its database session")
                return state
            try:
                yield start
            finally:
                workers.close()
                self.assertFalse(workers.any_alive(),
                                 "freeze worker survived statement timeout and cleanup")

    def wait_for_lock(self, controller, worker, *, key=None, blocker_pid=None):
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            if worker["done"].is_set():
                if worker["error"] is not None:
                    raise worker["error"]
                self.fail("freeze completed before the required concurrent lock was observed")
            if controller.waiting(worker["pid"], key=key, blocker_pid=blocker_pid):
                return
            worker["done"].wait(.02)
        self.fail("did not observe the required PostgreSQL lock before timeout")

    def completed_result(self, worker):
        self.assertTrue(worker["done"].wait(35), "freeze worker exceeded its statement timeout")
        if worker["error"] is not None:
            raise worker["error"]
        return worker["result"]

    def test_statement_snapshot_survives_concurrent_token_run_and_registration_changes(self):
        ids = [self.account(f"concurrent-{name}") for name in ("token", "run", "registration", "ready")]
        selected = self.selection(ids)
        identity = uuid.uuid4().hex
        with self.insert_gate(selected["id"]) as (controller, key, release):
            with self.freeze_workers(selected) as start:
                worker = start()
                self.wait_for_lock(controller, worker, key=key)
                # The INSERT statement is executing and its MVCC snapshot is
                # already fixed. Commit new business facts on another session.
                with sessions.concurrent_writer() as writer:
                    self.assertNotEqual(worker["pid"], writer.backend_pid)
                    self.assertNotEqual(controller.backend_pid, writer.backend_pid)
                    self.assertEqual(1, writer.remove_token(ids[0]))
                    blocker = writer.add_waiting_run(ids[1], identity)
                    writer.add_registration(ids[2])
                self.assertFalse(worker["done"].is_set())
                release()
                self.assertEqual("ready", self.completed_result(worker)["state"])
        original = self.rows(selected)
        parent, targets = original
        self.assertEqual({"ready": 4, "waiting_account": 0, "not_executable": 0}, parent["preflight_summary"])
        self.assertEqual(ids, [target["target_id"] for target in targets])
        for target in targets:
            check = target["match_evidence"]["preflight"]
            self.assertEqual((target["id"], "ready", None, None),
                             (check["target_id"], check["status"], check["reason_code"], check["blocker_run_id"]))
            self.assertTrue(target["baseline"]["has_access_token"])
            self.assertEqual(parent["selected_at"], datetime.fromisoformat(check["checked_at"]))
            self.assertEqual(parent["selected_at"], datetime.fromisoformat(target["baseline"]["plan_check"]["frozen_at"]))

        # A later selection must observe all three committed changes. The old
        # selection remains an immutable statement snapshot, including replay.
        latest = self.selection(ids)
        with sessions.bounded_freeze_sessions():
            self.freeze(latest)
            self.freeze(selected)
        latest_parent, latest_targets = self.rows(latest)
        self.assertEqual({"ready": 1, "waiting_account": 2, "not_executable": 1}, latest_parent["preflight_summary"])
        expected = [("not_executable", "access_token_missing", None), ("waiting_account", "account_busy", blocker),
                    ("waiting_account", "registration_in_progress", None), ("ready", None, None)]
        for target, wanted in zip(latest_targets, expected, strict=True):
            check = target["match_evidence"]["preflight"]
            self.assertEqual(wanted, (check["status"], check["reason_code"], check["blocker_run_id"]))
        self.assertFalse(latest_targets[0]["baseline"]["has_access_token"])
        self.assertEqual(original, self.rows(selected))

    def test_concurrent_freeze_replay_returns_identical_selection_without_duplicate_targets(self):
        ids = [self.account(f"replay-{number}") for number in range(3)]
        selected = self.selection(ids)
        with self.insert_gate(selected["id"]) as (controller, key, release):
            with self.freeze_workers(selected) as start:
                first = start()
                self.wait_for_lock(controller, first, key=key)
                second = start()
                self.assertNotEqual(first["pid"], second["pid"])
                self.wait_for_lock(controller, second, blocker_pid=first["pid"])
                release()
                first_result = self.completed_result(first)
                second_result = self.completed_result(second)
        self.assertEqual(first_result, second_result)
        self.assertEqual("ready", first_result["state"])
        self.assertEqual(3, first_result["target_count"])
        parent, targets = self.rows(selected)
        self.assertEqual({"ready": 3, "waiting_account": 0, "not_executable": 0}, parent["preflight_summary"])
        self.assertEqual(ids, [target["target_id"] for target in targets])
        self.assertEqual([1, 2, 3], [target["ordinal"] for target in targets])
        self.assertEqual(3, len({target["id"] for target in targets}))
        self.assertEqual([target["id"] for target in targets],
                         [target["match_evidence"]["preflight"]["target_id"] for target in targets])
        count, last_value = sessions.selection_allocations()
        self.assertEqual(3, count)
        self.assertEqual(max(target["id"] for target in targets), last_value)
        before = self.rows(selected)
        with sessions.bounded_freeze_sessions():
            self.freeze(selected)
        self.assertEqual(before, self.rows(selected))
