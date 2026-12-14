"""TaskCenterRetryStorageTests 的Preparation回归场景。"""
from __future__ import annotations
from importlib import import_module
from unittest.mock import patch
from psycopg.errors import SerializationFailure
from core.storage.operations import store
from tests.storage_support import operations_retry_history as history
from tests.storage_support.operations_retry_transaction import retry_scope
from tests.storage_support import operations_legacy_retry_probe as probe
from tests.storage_support import operations_retry_lock_observer as locks
from tests.storage_support import record_fixtures


class PreparationTaskCenterRetryStorageCases:
    def test_single_child_holding_account_can_reconcile_parent_without_bulk_deadlock(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        parent = store.create_runtime_task(task_type="account_completion", account_id=1,
            email="center-retry-1@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime",
            parent_task_id=parent["id"])
        with retry_scope() as work:
            work.set_run_status(child['run']['id'], "failed")
            work.set_task_status(child['id'], "failed")
        single_account_locked, bulk_parent_locked = Event(), Event()

        def single_child_order():
            with retry_scope() as work:
                work.lock_task(child["id"])
                work.lock_first_account()
                single_account_locked.set()
                if not bulk_parent_locked.wait(10):
                    raise RuntimeError("测试未取得批量父 Run 锁")
                work.lock_run(parent["run"]["id"])


        with ThreadPoolExecutor(max_workers=1) as pool:
            single = pool.submit(single_child_order)
            self.assertTrue(single_account_locked.wait(10))
            try:
                with retry_scope() as work, locks.observe_retry_locks("child_parent", reached=bulk_parent_locked):
                    reply = work.retry([{"task_id": child["id"]}])[child["id"]]
            finally:
                bulk_parent_locked.set()
            single.result(timeout=10)
        self.assertFalse(reply["accepted"])
        self.assertTrue(reply["busy"])
        self.assertEqual(len(history.run_history(task_id=child['id'])), 1)


    def test_prepare_only_locks_and_qualifies_without_new_run_or_queue_projection(self):
        created = self.tasks(2, task_type="plan_check")
        before_runs = history.run_history()
        before_tasks = history.task_history()
        before_events = history.event_history()
        before_accounts = [record_fixtures.snapshot_account(index) for index in (1, 2)]
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            prepared = work.prepare([
                {"task_id": row["task_id"], "data": {"request_only": "preserved"}} for row in created])
        self.assertEqual(prepared["replies"], {})
        self.assertEqual(prepared["selected_parents"], {})
        self.assertEqual([row["task_id"] for row in prepared["rows"]], [row["task_id"] for row in created])
        for row in prepared["rows"]:
            self.assertEqual(row["resource_family"], "openai_interactive")
            self.assertEqual(row["data"]["request_only"], "preserved")
        self.assertEqual(history.run_history(), before_runs)
        self.assertEqual(history.task_history(), before_tasks)
        self.assertEqual(history.event_history(), before_events)
        self.assertEqual([record_fixtures.snapshot_account(index) for index in (1, 2)], before_accounts)


    def test_filtered_commit_writes_only_selected_winner_and_preserves_other_prepared_row(self):
        created = self.tasks(2, task_type="plan_check")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        before_loser = history.task_history(task_id=created[1]['task_id'])[0]
        with retry_scope() as work:
            prepared = work.prepare([{"task_id": row["task_id"]} for row in created])
            result = work.commit_selected(prepared["rows"][:1])
        self.assertEqual(set(result), {created[0]["task_id"]})
        self.assertTrue(result[created[0]["task_id"]]["accepted"])
        self.assertEqual(history.task_history(task_id=created[1]['task_id'])[0], before_loser)
        self.assertEqual(len(history.run_history(appended_only=True)), 1)
        self.assertEqual(record_fixtures.snapshot_account(1)["plan_check_status"], "queued")
        self.assertIsNone(record_fixtures.snapshot_account(2)["plan_check_status"])


    def test_prepare_invalid_first_does_not_reserve_account_family_for_valid_later_task(self):
        invalid = self.tasks(task_type="plan_check")[0]
        valid_task = store.create_runtime_task(task_type="fixture_native", account_id=1,
            email="center-retry-1@example.test")
        with retry_scope() as work:
            work.mark_task_deactivated(invalid['task_id'])
            work.set_run_status(valid_task['run']['id'], "failed")
            work.set_task_status(valid_task['id'], "failed")
            leaf = import_module("core.storage.operations.bulk_retry_tasks")
            prepared = work.prepare([
                {"task_id": invalid["task_id"]}, {"task_id": valid_task["id"]}])
            self.assertEqual([row["task_id"] for row in prepared["rows"]], [valid_task["id"]])
            self.assertEqual(prepared["replies"][invalid["task_id"]]["error"], "账号已废号，禁止重跑")
            result = work.commit_selected(prepared["rows"])
        self.assertTrue(result[valid_task["id"]]["accepted"])
        self.assertEqual(len(history.run_history(task_id=invalid['task_id'], appended_only=True)), 0)


    def test_prepare_accepts_prelocked_parent_map_without_relocking_parent_run(self):
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime", parent_task_id=parent["id"])
        with retry_scope() as work:
            work.set_run_status(child['run']['id'], "failed")
            work.set_task_status(child['id'], "failed")
            leaf = import_module("core.storage.operations.bulk_retry_tasks")
            parents = work.lock_parents([child["id"]])
            with patch.object(leaf, "_prelock_selected_parents",
                              side_effect=AssertionError("外层已按所有来源锁父上下文")):
                prepared = work.prepare([{"task_id": child["id"]}], selected_parents=parents)
            self.assertEqual(prepared["selected_parents"], parents)
            reply = work.commit_selected(prepared["rows"])
        self.assertTrue(reply[child["id"]]["accepted"])


    def test_prepare_rejects_account_identity_changed_before_task_lock(self):
        created = self.tasks(task_type="plan_check")[0]
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work, locks.change_task_identity_before_lock(created["task_id"]) as changed:
            prepared = work.prepare([{"task_id": created["task_id"]}])
        self.assertTrue(changed)
        self.assertEqual(prepared["rows"], [])
        self.assertTrue(prepared["replies"][created["task_id"]]["busy"])
        self.assertEqual(len(history.run_history()), 1)
        self.assertIsNone(record_fixtures.snapshot_account(2)["plan_check_status"])


    def test_prepare_restarts_wave_when_child_links_to_unlocked_parent(self):
        child = self.tasks(task_type="twofa_setup", source_system="webui_runtime")[0]
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="late-parent@example.test", resource_family="completion_coordinator")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with self.assertRaises(SerializationFailure):
            with retry_scope() as work, locks.change_task_identity_before_lock(child["task_id"], new_parent=parent["id"]) as changed:
                work.prepare([{"task_id": child["task_id"]}])
        self.assertTrue(changed)
        self.assertEqual(len(history.run_history(task_id=child['task_id'])), 1)


    def test_public_commit_failure_rolls_back_winner_only_and_preserves_caller_prior_write(self):
        created = self.tasks(2, task_type="plan_check")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            work.update_account(3, {'note': '调用方先前事实'})
            prepared = work.prepare([{"task_id": row["task_id"]} for row in created])
            try:
                with probe.fail_event_write(message="提交回执故障"):
                    work.commit_selected(prepared["rows"][:1])
            except RuntimeError:
                pass
        self.assertEqual(record_fixtures.snapshot_account(3)["note"], "调用方先前事实")
        self.assertEqual(len(history.run_history()), 2)
        self.assertEqual({row["status"] for row in history.task_history()}, {"failed"})
        self.assertIsNone(record_fixtures.snapshot_account(1)["plan_check_status"])


    def test_existing_retry_preserves_group_reuse_across_chunks_after_invalid_first(self):
        created = self.tasks(5)
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            work.mark_task_deactivated(created[0]['task_id'])
            with patch.object(leaf, "_CHUNK_SIZE", 2):
                replies = work.retry([
                    {"task_id": row["task_id"], "group_key": "same-original-handler-request"} for row in created])
        self.assertFalse(replies[created[0]["task_id"]]["accepted"])
        winner = replies[created[1]["task_id"]]
        self.assertTrue(winner["accepted"])
        for row in created[2:]:
            self.assertTrue(replies[row["task_id"]]["reused"])
            self.assertEqual(replies[row["task_id"]]["run_id"], winner["run_id"])
        self.assertEqual(len(history.run_history(appended_only=True)), 1)
