"""TaskCenterRetryStorageTests 的Locks回归场景。"""
from __future__ import annotations
from core.storage.operations import store
from tests.storage_support import operations_retry_history as history
from tests.storage_support.operations_retry_transaction import retry_scope
from tests.storage_support import operations_retry_lock_observer as locks


class LocksTaskCenterRetryStorageCases:
    def test_previous_run_lock_is_not_taken_after_task_lock(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        created = self.tasks()[0]
        run_locked, task_locked = Event(), Event()

        def late_update():
            with retry_scope() as work:
                work.lock_run(created["run_id"])
                run_locked.set()
                if not task_locked.wait(10):
                    raise RuntimeError("测试未取得 Task 锁")
                work.touch_task(created['task_id'])


        with ThreadPoolExecutor(max_workers=1) as pool:
            late = pool.submit(late_update)
            self.assertTrue(run_locked.wait(10))
            try:
                with retry_scope() as work, locks.observe_retry_locks("latest", reached=task_locked):
                    reply = work.retry([{"task_id": created["task_id"]}])
            finally:
                task_locked.set()
            late.result(timeout=10)
        self.assertTrue(reply[created["task_id"]]["accepted"])


    def test_traditional_batch_projection_is_scoped_to_changed_tasks(self):
        created = self.tasks(3)
        batches = [store.create_runtime_batch(batch_type="fixture", title=f"fixture {index}", requested_count=1)
                   for index in range(3)]
        with retry_scope() as work:
            for task, batch in zip(created, batches, strict=True):
                work.assign_task_batch(task, batch)
        untouched = history.batch_history(batches[2]['id'])[0]
        with retry_scope() as work:
            reply = work.retry([{"task_id": task["task_id"]} for task in created[:2]])
        self.assertTrue(all(row["accepted"] for row in reply.values()))
        for batch in batches[:2]:
            result = history.batch_history(batch['id'])[0]
            self.assertEqual((result["status"], result["queued_count"]), ("queued", 1))
        self.assertEqual(history.batch_history(batches[2]['id'])[0], untouched)


    def test_selected_active_parent_and_child_do_not_reverse_worker_run_task_locks(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime",
            parent_task_id=parent["id"])
        with retry_scope() as work:
            work.set_run_status(child['run']['id'], "failed")
            work.set_task_status(child['id'], "failed")
            work.set_run_status(parent['run']['id'], "queued")
            work.set_task_status(parent['id'], "queued")
        worker_holds_run, allow_worker_task = Event(), Event()


        with locks.observe_retry_locks("worker_parent", reached=worker_holds_run, proceed=allow_worker_task), ThreadPoolExecutor(max_workers=1,
                thread_name_prefix="retry-worker") as pool:
            worker = pool.submit(store.claim_run, parent["run"]["id"],
                execution_id="parent-worker", worker_pid=1)
            self.assertTrue(worker_holds_run.wait(10))
            try:
                with retry_scope() as work:
                    reply = work.retry([{"task_id": parent["id"]}, {"task_id": child["id"]}])
            finally:
                allow_worker_task.set()
            self.assertEqual(worker.result(timeout=10)["status"], "running")
        self.assertFalse(reply[parent["id"]]["accepted"])
        self.assertTrue(reply[parent["id"]]["busy"])
        self.assertTrue(reply[child["id"]]["accepted"])


    def test_single_retry_task_then_account_lock_does_not_deadlock_bulk(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        created = self.tasks()[0]
        task_locked, account_locked = Event(), Event()

        def single_retry_order():
            with retry_scope() as work:
                work.lock_task(created["task_id"])
                task_locked.set()
                if not account_locked.wait(10):
                    raise RuntimeError("测试未取得批量账号锁")
                return work.lock_first_account()


        with ThreadPoolExecutor(max_workers=1) as pool:
            single = pool.submit(single_retry_order)
            self.assertTrue(task_locked.wait(10))
            try:
                with retry_scope() as work, locks.observe_retry_locks("accounts", reached=account_locked):
                    reply = work.retry([{"task_id": created["task_id"]}])[created["task_id"]]
            finally:
                account_locked.set()
            self.assertEqual(single.result(timeout=10)["id"], 1)
        self.assertFalse(reply["accepted"])
        self.assertTrue(reply["busy"])
        self.assertEqual(len(history.run_history()), 1)


    def test_child_only_prelocks_account_parent_before_child_account(self):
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
            work.set_run_status(parent['run']['id'], "queued")
            work.set_task_status(parent['id'], "queued")
        worker_run_locked, retry_reaches_parent_run = Event(), Event()

        def worker():
            with retry_scope() as work:
                work.lock_run(parent["run"]["id"])
                worker_run_locked.set()
                if not retry_reaches_parent_run.wait(10):
                    raise RuntimeError("测试未先读取父 Run")
                work.lock_first_account()
                work.touch_task(parent['id'])


        with ThreadPoolExecutor(max_workers=1) as pool:
            waiting_worker = pool.submit(worker)
            self.assertTrue(worker_run_locked.wait(10))
            try:
                with retry_scope() as work, locks.observe_retry_locks("parent_runs", reached=retry_reaches_parent_run):
                    reply = work.retry([{"task_id": child["id"]}])
            finally:
                retry_reaches_parent_run.set()
            waiting_worker.result(timeout=10)
        self.assertTrue(reply[child["id"]]["accepted"])


    def test_parent_generation_change_retries_wave_before_any_run_append(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Event
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        child = store.create_runtime_task(task_type="twofa_setup", account_id=1,
            email="center-retry-1@example.test", source_system="webui_runtime",
            parent_task_id=parent["id"])
        with retry_scope() as work:
            work.fail_all_tasks_and_runs()
        observed_parent = Event()
        replacement_done = Event()
        observed_count = []

        def replace_parent():
            if not observed_parent.wait(10):
                raise RuntimeError("测试未观察父代次")
            replacement = store.retry_runtime_task(parent["id"])
            replacement_done.set()
            return replacement


        with ThreadPoolExecutor(max_workers=1) as pool:
            replace = pool.submit(replace_parent)
            try:
                with retry_scope() as work, locks.observe_retry_locks("replace_parent", reached=observed_parent, proceed=replacement_done, seen=observed_count):
                    reply = work.retry([{"task_id": child["id"]}])
            finally:
                observed_parent.set()
                replacement_done.set()
            replacement = replace.result(timeout=10)
        self.assertTrue(reply[child["id"]]["accepted"])
        self.assertEqual(len(history.run_history(task_id=child['id'], appended_only=True)), 1)
        self.assertEqual(history.task_history(task_id=parent['id'])[0]["last_run_id"], replacement["id"])
