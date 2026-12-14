"""Gateway 调度的独立主题回归。"""
from __future__ import annotations
from functools import partial
from types import SimpleNamespace
from unittest.mock import patch


from tests.operations.support_gateway_dispatcher import _UnstartedDispatchFuture


class DispatcherCapacityCases:
    def test_registered_dispatch_is_task_type_based_and_does_not_duplicate_legacy_rows(self):
        from core.operations import task_gateway

        submitted: list[int] = []

        Future = _UnstartedDispatchFuture

        class Executor:
            def available_slots(self):
                return 1

            def try_submit(self, handler, run_id):
                submitted.append(int(run_id))
                return Future()

        def list_dispatchable_runs(**kwargs):
            self.assertIn("native_operations", kwargs["source_systems"])
            self.assertNotIn("account_action_tasks", kwargs["source_systems"])
            return [
                {"id": 7002, "task_type": "maintenance_test", "source_system": "account_action_tasks"},
                {"id": 7001, "task_type": "maintenance_test", "source_system": "native_operations"},
            ]

        operation = SimpleNamespace(list_dispatchable_runs=list_dispatchable_runs)
        with (
            patch.object(task_gateway, "_operation", return_value=operation),
            patch.object(task_gateway, "_executor", return_value=Executor()),
        ):
            task_gateway.register_dispatch_handler("maintenance_test", lambda _run_id: None)
            self.assertEqual(1, task_gateway.dispatch_registered_once(limit=10))

        self.assertEqual([7001], submitted)


    def test_resource_capacity_skips_full_resource_without_blocking_another_resource(self):
        from core.operations import task_gateway

        submitted = []
        callbacks = []
        completed = set()
        rows = [
            {"id": 7101, "task_type": "maintenance_capacity_test", "source_system": "native_operations", "data": {"resource_id": "resource_a"}},
            {"id": 7102, "task_type": "maintenance_capacity_test", "source_system": "native_operations", "data": {"resource_id": "resource_a"}},
            {"id": 7103, "task_type": "maintenance_capacity_test", "source_system": "native_operations", "data": {"resource_id": "resource_b"}},
        ]

        Future = partial(_UnstartedDispatchFuture, callbacks)

        class Executor:
            def available_slots(self):
                return 3

            def try_submit(self, handler, run_id):
                submitted.append(int(run_id))
                return Future()

        operation = SimpleNamespace(
            list_dispatchable_runs=lambda **_kwargs: [
                row for row in rows if int(row["id"]) not in completed
            ]
        )
        try:
            with (
                patch.object(task_gateway, "_operation", return_value=operation),
                patch.object(task_gateway, "_executor", return_value=Executor()),
            ):
                task_gateway.register_dispatch_handler(
                    "maintenance_capacity_test",
                    lambda _run_id: None,
                    dispatch_capacity_key=lambda run: run["data"]["resource_id"],
                    dispatch_capacity_limit=lambda _key: 1,
                )
                self.assertEqual(2, task_gateway.dispatch_registered_once(limit=10))
                self.assertEqual([7101, 7103], submitted)
                completed.add(7101)
                callbacks[0](None)
                self.assertEqual(1, task_gateway.dispatch_registered_once(limit=10))
                for callback in callbacks[1:]:
                    callback(None)
        finally:
            task_gateway.unregister_dispatch_handler("maintenance_capacity_test")
            for run_id in (7101, 7102, 7103):
                task_gateway.release_dispatch(run_id)

        self.assertEqual([7101, 7103, 7102], submitted)


    def test_resource_capacity_is_released_when_executor_rejects_submission(self):
        from core.operations import task_gateway

        submitted = []
        rows = [
            {"id": 7201, "task_type": "maintenance_capacity_reject_test", "source_system": "native_operations", "data": {"resource_id": "resource_a"}},
            {"id": 7202, "task_type": "maintenance_capacity_reject_test", "source_system": "native_operations", "data": {"resource_id": "resource_a"}},
        ]

        Future = _UnstartedDispatchFuture

        class Executor:
            def available_slots(self):
                return 2

            def try_submit(self, handler, run_id):
                submitted.append(int(run_id))
                if int(run_id) == 7201:
                    raise RuntimeError("executor unavailable")
                return Future()

        operation = SimpleNamespace(list_dispatchable_runs=lambda **_kwargs: rows)
        try:
            with (
                patch.object(task_gateway, "_operation", return_value=operation),
                patch.object(task_gateway, "_executor", return_value=Executor()),
            ):
                task_gateway.register_dispatch_handler(
                    "maintenance_capacity_reject_test",
                    lambda _run_id: None,
                    dispatch_capacity_key=lambda run: run["data"]["resource_id"],
                    dispatch_capacity_limit=lambda _key: 1,
                )
                self.assertEqual(1, task_gateway.dispatch_registered_once(limit=10))
        finally:
            task_gateway.unregister_dispatch_handler("maintenance_capacity_reject_test")
            for run_id in (7201, 7202):
                task_gateway.release_dispatch(run_id)

        self.assertEqual([7201, 7202], submitted)
