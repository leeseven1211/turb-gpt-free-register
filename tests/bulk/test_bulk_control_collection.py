"""真实 PostgreSQL 验证控制结算的集合写入与精确取消边界。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection

import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Event
from unittest.mock import patch

from psycopg import Cursor

from core.bulk_operations import adapters
from core.storage import records
from core.storage.operations import bulk, bulk_control, bulk_runtime, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import bulk_control_collection_scenario
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import bulk_control_snapshots as control_facts
from tests.storage_support import bulk_control_actions as control_actions


class BulkControlCollectionTests(PostgresTestCase):
    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        record_fixtures.seed_accounts([
            {"id": index, "email": f"control-{index}@example.test", "access_token": "isolated-value",
             "status": "success"} for index in range(1, 121)
        ])
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("core.bulk_operations.catalog.capture_settings",
            return_value={"config_revision": "control-test", "effective_settings": {}}))
        self.stack.enter_context(patch("core.operations.task_gateway.notify_dispatch"))
        self.stack.enter_context(patch("core.accounts.liveness.service.deployment_unavailable", return_value=None))

    def batch(self, ids, *, key="plan_check", submit=True):
        selection = bulk.create_selection(request_key=uuid.uuid4().hex,
            source={"kind": "ids", "ids": list(ids)}, operation_key=key, parameters={},
            config_revision="control-test", config_snapshot={
                "auto_refresh_at_enabled": True, "countries": ["JP"], "config_snapshot_revision": 1,
            })
        freeze_account_selection(selection["id"])
        batch = bulk.create_batch(request_key=uuid.uuid4().hex, selection_id=selection["id"],
            selection_revision=1, operation_key=key, parameters={}, config_revision="control-test",
            max_concurrency=64)
        if submit:
            self.assertEqual(bulk.process_batch(batch["id"], adapters.submit_chunk, limit=100)["submitted"], len(ids))
        else:
            bulk.materialize_targets(batch["id"], limit=100)
        return batch

    def command(self, batch, *, action="cancel_not_started"):
        return bulk.request_control(batch["id"], request_key=uuid.uuid4().hex,
            action=action, expected_control_revision=1)


    def measure(self, command):
        return control_actions.settlement_statement_markers(command)

    def test_hundred_queued_cancellations_have_constant_sql(self):
        small = self.batch([1])
        large = self.batch(list(range(2, 102)))
        one = self.measure(self.command(small))
        hundred = self.measure(self.command(large))
        print(f"控制结算 SQL：1 个目标={len(one)}，100 个目标={len(hundred)}")
        self.assertLessEqual(len(hundred), len(one) + 2,
            f"1个目标 {len(one)} SQL；100个目标 {len(hundred)} SQL")
        self.assertLessEqual(len(hundred), 50)
        self.assertEqual({row["status"] for row in control_facts.runs_all()}, {"cancelled"})
        events = control_facts.events_cancel_requested()
        self.assertEqual(len(events), 101)

    def test_refresh_queue_release_is_precise_and_constant_sql(self):
        batch = self.batch([1, 2, 3], key="token_refresh")
        record_fixtures.update_account(2, changes={"live_check_queued_at": "newer-queue"})
        record_fixtures.update_account(3, changes={"live_check_trigger": "auto"})
        self.measure(self.command(batch))
        first = record_fixtures.snapshot_account(1)
        self.assertEqual(first["live_check_status"], "cancelled")
        self.assertFalse(first["live_check_ok"])
        self.assertEqual(first["live_check_error"], "批量任务取消未开始")
        self.assertEqual(record_fixtures.snapshot_account(2)["live_check_status"], "queued")
        self.assertEqual(record_fixtures.snapshot_account(3)["live_check_status"], "queued")

    def test_replay_keeps_one_event_and_revision_per_target(self):
        batch = self.batch([1, 2, 3])
        before = control_facts.batch_target_rounds_all()
        command = self.command(batch)
        bulk.settle_control(command["id"])
        once = control_facts.batch_target_rounds_all()
        bulk.settle_control(command["id"])
        bulk.settle_control(command["id"])
        self.assertEqual(control_facts.batch_target_rounds_all(), once)
        self.assertEqual([row["source_revision"] for row in once],
                         [row["source_revision"] + 1 for row in before])
        self.assertEqual(len(control_facts.events_cancel_requested()), 3)
        outbox = control_facts.projection_outbox_all()
        self.assertEqual(len({row["event_key"] for row in outbox}), len(outbox))
        bulk.project_pending()
        self.assertEqual(bulk.get_batch(batch["id"])["counts"]["cancelled"], 3)

    def test_scope_without_owned_runs_keeps_other_batch_untouched(self):
        selected = self.batch([1, 2], submit=False)
        other = self.batch([3, 4])
        before = control_facts.runs_batch_id(other['id'])
        bulk.settle_control(self.command(selected)["id"])
        self.assertEqual(control_facts.runs_batch_id(other['id']), before)
        targets = control_facts.batch_target_rounds_batch_id(selected['id'])
        self.assertEqual({row["admission_state"] for row in targets}, {"cancelled"})
        self.assertEqual({row["chain_state"] for row in targets}, {"closed"})

    def test_external_blocker_run_is_not_cancelled(self):
        selected = self.batch([1], submit=False)
        self.batch([2])
        blocker = control_facts.runs_all()[0]
        target = control_facts.batch_target_rounds_batch_id(selected['id'])[0]
        bulk_control_collection_scenario.external_blocker_run_is_not_cancelled_database_5(blocker, target)
        bulk.settle_control(self.command(selected)["id"])
        self.assertEqual(control_facts.runs_all()[0], blocker)
        self.assertEqual(control_facts.batch_target_rounds_id(target['id'])[0]["admission_state"], "cancelled")

    def test_stop_running_is_cooperative_and_retains_lease(self):
        batch = self.batch([1, 2])
        runs = control_facts.runs_all()
        claimed = store.claim_run(runs[0]["id"], execution_id="control-running-owner", worker_pid=1)
        self.assertEqual(claimed["status"], "running")
        bulk_control_collection_scenario.stop_running_is_cooperative_and_retains_lease_database_5(runs)
        before = control_facts.account_operation_leases_run_id(runs[0]['id'])
        bulk.settle_control(self.command(batch, action="request_stop")["id"])
        after = control_facts.runs_all()
        self.assertEqual([row["status"] for row in after], ["cancelling", "cancelled"])
        self.assertIsNone(after[0]["completed_at"])
        leases = control_facts.account_operation_leases_run_id(runs[0]['id'])
        self.assertTrue(leases)
        self.assertIsNotNone(leases[0]["cancel_requested_at"])
        self.assertEqual(leases[0]["lease_token"], before[0]["lease_token"])

    def test_cancel_not_started_skips_started_chain(self):
        batch = self.batch([1, 2])
        runs = control_facts.runs_all()
        store.claim_run(runs[0]["id"], execution_id="control-started-owner", worker_pid=1)
        before = store.get_run(runs[0]["id"])
        bulk.settle_control(self.command(batch)["id"])
        self.assertEqual(store.get_run(runs[0]["id"]), before)
        self.assertEqual(store.get_run(runs[1]["id"])["status"], "cancelled")

    def test_control_blocks_claim_before_collection_settlement(self):
        batch = self.batch([1])
        run_id = control_facts.runs_all()[0]["id"]
        command = self.command(batch)
        with self.assertRaises(bulk.BulkError):
            store.claim_run(run_id, execution_id="late-claim", worker_pid=1)
        self.assertEqual(store.get_run(run_id)["status"], "queued")
        bulk.settle_control(command["id"])
        self.assertEqual(store.get_run(run_id)["status"], "cancelled")

    def test_claim_wins_control_race_and_started_run_is_preserved(self):
        batch = self.batch([1])
        run_id = control_facts.runs_all()[0]["id"]
        claimed_target = Event()
        release_claim = Event()
        control_waiting = Event()
        with control_actions.claim_control_race(claimed_target, release_claim, control_waiting), \
                ThreadPoolExecutor(max_workers=2) as pool:
            claim = pool.submit(store.claim_run, run_id, execution_id="claim-race-winner", worker_pid=1)
            try:
                self.assertTrue(claimed_target.wait(10))
                control = pool.submit(self.command, batch)
                self.assertTrue(control_waiting.wait(10))
            finally:
                release_claim.set()
            self.assertEqual(claim.result(timeout=10)["status"], "running")
            command = control.result(timeout=10)
        bulk.settle_control(command["id"])
        run = store.get_run(run_id)
        self.assertEqual(run["status"], "running")
        self.assertIsNone(run["cancel_requested_at"])

    def test_injected_callback_remains_supported(self):
        batch = self.batch([1, 2])
        called = []


        bulk.settle_control(self.command(batch)["id"], cancel_run=control_actions.cancellation_recorder(called))
        self.assertEqual(called, [row["id"] for row in control_facts.runs_all()])
        self.assertEqual({row["status"] for row in control_facts.runs_all()}, {"cancelled"})

    def test_outbox_failure_rolls_back_runs_events_accounts_and_cursor(self):
        batch = self.batch([1, 2], key="token_refresh")
        command = self.command(batch)
        before = control_facts.batch_target_rounds_all()
        accounts = [record_fixtures.snapshot_account(index) for index in (1, 2)]
        with patch.object(bulk_control, "record_managed_changes_many", side_effect=RuntimeError("outbox rollback")):
            with self.assertRaisesRegex(RuntimeError, "outbox rollback"):
                bulk.settle_control(command["id"])
        self.assertEqual({row["status"] for row in control_facts.runs_all()}, {"queued"})
        self.assertEqual(control_facts.events_cancel_requested(), [])
        self.assertEqual(control_facts.batch_target_rounds_all(), before)
        self.assertEqual([record_fixtures.snapshot_account(index) for index in (1, 2)], accounts)
        self.assertEqual(control_facts.batch_control_commands_all()[0]["settlement_cursor"], 0)
        bulk.settle_control(command["id"])
        self.assertEqual({row["status"] for row in control_facts.runs_all()}, {"cancelled"})

    def test_round_control_does_not_cancel_previous_round(self):
        batch = self.batch([1, 2])
        before = control_facts.runs_all()
        retry = bulk.create_round(batch["id"], request_key="control-only-second-round",
            source={"view": "current"}, selection={"kind": "all"})
        bulk.freeze_round(retry["id"])
        bulk.materialize_targets(batch["id"], limit=100)
        command = bulk.request_control(batch["id"], request_key="round-scoped-control",
            action="cancel_not_started", expected_control_revision=2, round_id=retry["id"])
        bulk.settle_control(command["id"])
        self.assertEqual(control_facts.runs_all(), before)
        selected = control_facts.batch_target_rounds_round_id(retry['id'])
        self.assertEqual(len(selected), 2)
        self.assertEqual({row["admission_state"] for row in selected}, {"cancelled"})
        self.assertEqual({row["chain_state"] for row in selected}, {"closed"})

    def test_many_fact_hook_deduplicates_ids_and_waits_for_current_parent_receipt(self):
        self.batch([1])
        run = control_facts.runs_all()[0]
        task = control_facts.tasks_all()[0]
        target = control_facts.batch_target_rounds_all()[0]
        dependency_id, changed = control_actions.record_parent_receipt_gap(task, run, target)
        self.assertEqual(changed, {target["id"]: target["source_revision"] + 1})
        current = control_facts.batch_target_rounds_all()[0]
        self.assertEqual(current["chain_state"], "started")
        self.assertIsNone(current["chain_closed_at"])
        bulk_control_collection_scenario.many_fact_hook_deduplicates_ids_and_waits_for_current_parent_receipt_database_10(dependency_id, run, target)
        self.assertEqual(control_facts.batch_target_rounds_all()[0]["chain_state"], "closed")
