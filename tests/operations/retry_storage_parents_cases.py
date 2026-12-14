"""TaskCenterRetryStorageTests 的Parents回归场景。"""
from __future__ import annotations
from importlib import import_module
from core.storage.operations import store
from tests.storage_support import operations_retry_history as history
from tests.storage_support.operations_retry_transaction import retry_scope
from tests.storage_support import operations_retry_lock_observer as locks
from tests.storage_support import record_fixtures


class ParentsTaskCenterRetryStorageCases:
    def test_public_parent_prelock_returns_precise_parent_generation(self):
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime",
            parent_task_id=parent["id"])
        unrelated = store.create_runtime_task(task_type="fixture_native", account_id=2,
            email="center-retry-2@example.test")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            self.assertEqual(work.lock_parents([child["id"], child["id"]]),
                             {parent["id"]: parent["run"]["id"]})
            self.assertEqual(work.lock_parents([unrelated["id"]]), {})


    def test_external_registration_parent_contexts_join_native_contexts_in_same_wave(self):
        first_batch = store.create_runtime_batch(batch_type="fixture", title="注册后处理", requested_count=1)
        second_batch = store.create_runtime_batch(batch_type="fixture", title="原生重试", requested_count=1)
        additional = store.create_runtime_task(task_type="registration_resume", account_id=None,
            email="additional@example.test", source_system="registration_jobs",
            batch_id=first_batch["id"], resource_family="registration_chain")
        native = store.create_runtime_task(task_type="registration_resume", account_id=None,
            email="native@example.test", source_system="registration_chains",
            batch_id=second_batch["id"], resource_family="registration_chain")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", parent_task_id=native["id"],
            data={"registration_completion": True})
        unrelated = store.create_runtime_task(task_type="fixture_native", account_id=2,
            email="center-retry-2@example.test")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            parents = work.lock_parents([child["id"]],
                additional_parent_task_ids=[additional["id"], additional["id"]])
            self.assertEqual(parents, {
                additional["id"]: additional["run"]["id"], native["id"]: native["run"]["id"]})
            self.assertEqual(work.projection_queue_batches(), [first_batch["id"], second_batch["id"]])
            advisory, unlocked_runs, unlocked_tasks = locks.parent_lock_observer(
                [first_batch["id"], second_batch["id"]],
                [additional["run"]["id"], native["run"]["id"], unrelated["run"]["id"]],
                [additional["id"], native["id"], unrelated["id"]])
            self.assertEqual(advisory, [False, False])
            self.assertEqual(unlocked_runs, [unrelated["run"]["id"]])
            self.assertEqual(unlocked_tasks, [unrelated["id"]])


    def test_external_parent_contexts_are_locked_without_native_candidates(self):
        parent = store.create_runtime_task(task_type="registration_resume", account_id=None,
            email="additional-only@example.test", source_system="registration_jobs",
            resource_family="registration_chain")
        leaf = import_module("core.storage.operations.bulk_retry_tasks")
        with retry_scope() as work:
            self.assertEqual(work.lock_parents([],
                additional_parent_task_ids=[parent["id"]]), {parent["id"]: parent["run"]["id"]})


    def test_registration_password_handoff_reconciles_current_parent_only(self):
        child = self.tasks(task_type="password_setup", source_system="webui_runtime")[0]
        job_id = record_fixtures.create_registration_job({"email": "center-retry-1@example.test",
            "account_id": 1, "status": "partial_success"})
        parent = store.create_runtime_task(task_type="registration_resume", account_id=None,
            email="center-retry-1@example.test", source_system="registration_chains", source_id=str(job_id),
            resource_family="registration_chain", data={"completion_handoff": {
                "task_id": child["task_id"], "run_id": child["run_id"], "remaining_error": ""}})
        with retry_scope() as work:
            work.bind_registration_source(parent['run']['id'], job_id)
            work.set_task_status(parent['id'], "partial_success")
            reply = work.retry([{"task_id": child["task_id"]}])
        self.assertTrue(reply[child["task_id"]]["accepted"])
        parent_task = history.task_history(task_id=parent['id'])[0]
        self.assertEqual(parent_task["status"], "waiting")
        self.assertEqual(parent_task["last_run_id"], parent["run"]["id"])
        parent_run = store.get_run(parent_task["last_run_id"])
        self.assertEqual(parent_run["result_summary"]["completion_handoff"]["run_id"],
                         reply[child["task_id"]]["run_id"])


    def test_managed_marker_never_enters_generic_retry(self):
        created = self.tasks()[0]
        with retry_scope() as work:
            work.mark_managed_target(created['run_id'])
            reply = work.retry([{"task_id": created["task_id"]}])
        self.assertTrue(reply[created["task_id"]]["managed"])
        self.assertFalse(reply[created["task_id"]]["accepted"])
        self.assertEqual(len(history.run_history()), 1)


    def test_concurrent_retry_keeps_only_one_new_attempt(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        created = self.tasks()[0]
        ready = Barrier(2)

        def submit():
            ready.wait(timeout=10)
            with retry_scope() as work:
                return work.retry([{"task_id": created["task_id"]}])[created["task_id"]]

        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.submit(submit), pool.submit(submit)
            replies = [left.result(timeout=15), right.result(timeout=15)]
        self.assertCountEqual([row["accepted"] for row in replies], [True, False])
        self.assertEqual(len(history.run_history(appended_only=True)), 1)
