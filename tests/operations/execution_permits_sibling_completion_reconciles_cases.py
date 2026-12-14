"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.storage.operations import store
from core.storage.operations import runtime as operation_runtime


class ExecutionPermitTestsPart5:
    def test_sibling_completion_reconciles_parent_without_locking_other_workers_task(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                           resource_family="completion_coordinator")
        children = [store.create_runtime_task(task_type="token_refresh", account_id=None, email="", data={},
                                             parent_task_id=parent["id"]) for _ in range(2)]
        barrier = threading.Barrier(2)
        original = operation_runtime._reconcile_parent_task_cur

        def together(cur, parent_task_id, **kwargs):
            barrier.wait(timeout=5)
            return original(cur, parent_task_id, **kwargs)

        with patch.object(operation_runtime, "_reconcile_parent_task_cur", side_effect=together), ThreadPoolExecutor(max_workers=2) as pool:
            results = [pool.submit(store.finish_run, child["run"]["id"], status="success") for child in children]
            for result in results:
                result.result(timeout=10)
        self.assertEqual("success", store.get_task(parent["id"], include_events=False)["status"])

    def test_legacy_dependencies_with_multiple_parent_runs_never_mutate_or_reopen_current_run(self):
        from webui import runtime

        self.policy(GLOBAL_TASK_WORKERS=1)
        for child_status in ("success", "failed"):
            with self.subTest(child_status=child_status):
                parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                                   source_system="webui_runtime", resource_family="completion_coordinator")
                store.finish_run(parent["run"]["id"], status="partial_success")
                dependency = store.register_task_dependency(parent_source_system="webui_runtime", parent_source_id=str(parent["id"]),
                    child_source_system="legacy_child", child_source_id=str(parent["id"]), dependency_type="account_completion", payload={})
                store.mark_task_dependency_ready(child_source_system="legacy_child", child_source_id=str(parent["id"]), child_status=child_status)
                new_run = store.retry_runtime_task(parent["id"])
                claimed = store.claim_task_dependency(dependency["id"])
                runtime._handle_ready_completion_dependency(claimed)
                detail = store.get_task(parent["id"], include_events=False)
                self.assertEqual(2, len(detail["runs"]))
                self.assertEqual(new_run["id"], detail["last_run_id"])
                self.assertEqual("queued", store.get_run(new_run["id"])["status"])

    def test_legacy_single_parent_run_dependency_still_recovers_normally(self):
        from webui import runtime

        self.policy(GLOBAL_TASK_WORKERS=1)
        for child_status in ("success", "failed"):
            with self.subTest(child_status=child_status):
                parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                                   source_system="webui_runtime", resource_family="completion_coordinator")
                store.finish_run(parent["run"]["id"], status="partial_success")
                dependency = store.register_task_dependency(parent_source_system="webui_runtime", parent_source_id=str(parent["id"]),
                    child_source_system="legacy_child", child_source_id=str(parent["id"]), dependency_type="account_completion", payload={})
                store.mark_task_dependency_ready(child_source_system="legacy_child", child_source_id=str(parent["id"]), child_status=child_status)
                claimed = store.claim_task_dependency(dependency["id"])
                runtime._handle_ready_completion_dependency(claimed)
                detail = store.get_task(parent["id"], include_events=False)
                if child_status == "success":
                    self.assertEqual(2, len(detail["runs"]))
                    self.assertEqual("queued", detail["status"])
                else:
                    self.assertEqual(1, len(detail["runs"]))
                    self.assertEqual("partial_success", detail["status"])

    def test_dependency_auto_retry_cas_ignores_a_newer_manual_run(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                           resource_family="completion_coordinator")
        store.finish_run(parent["run"]["id"], status="partial_success")
        newer = store.retry_runtime_task(parent["id"])
        ignored = store.retry_runtime_task(parent["id"], trigger="dependency_resume",
                                           expected_previous_run_id=parent["run"]["id"])
        self.assertTrue(ignored["dependency_stale"])
        self.assertEqual(newer["id"], store.get_task(parent["id"], include_events=False)["last_run_id"])
