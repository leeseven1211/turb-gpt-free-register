"""周期调度回归，测试依赖与生命周期用例按职责拆分。"""
from __future__ import annotations

import importlib
import threading
import types
import unittest
from contextlib import ExitStack, contextmanager
from unittest.mock import Mock, call, patch

from core.runtime import periodic, scheduler_state as scheduler, process
from core.storage import scheduler_state as scheduler_store
from core.storage.operations import projection
from tests.runtime import periodic_lifecycle_fakes as support
from tests.runtime.periodic_lifecycle_fakes import (
    RuntimeContextTestCase, FakeDatabase, FakeThread, ScriptedStop,
)

load = importlib.import_module


class ProjectionStopTests(RuntimeContextTestCase):
    def test_stop_timeout_keeps_thread_reference_and_returns_false(self):
        worker = FakeThread()
        worker.alive = True
        with patch.object(projection, "_PROJECTION_WORKER", worker):
            self.assertFalse(projection.stop_projection_worker(timeout=0))
            self.assertIs(projection._PROJECTION_WORKER, worker)
            self.assertTrue(projection.projection_worker_status()["alive"])
            self.assertEqual(worker.join_calls, [0.0])

    def test_already_stopped_is_success(self):
        with patch.object(projection, "_PROJECTION_WORKER", None):
            self.assertTrue(projection.stop_projection_worker(timeout=0))

    def test_actual_thread_exit_clears_reference(self):
        worker = FakeThread()
        worker.alive = True
        worker.exit_on_join = True
        with patch.object(projection, "_PROJECTION_WORKER", worker):
            self.assertTrue(projection.stop_projection_worker(timeout=1))
            self.assertIsNone(projection._PROJECTION_WORKER)

    def test_current_thread_never_joins_itself(self):
        worker = FakeThread()
        worker.alive = True
        with patch.object(projection, "_PROJECTION_WORKER", worker), \
             patch.object(projection.threading, "current_thread", return_value=worker):
            self.assertFalse(projection.stop_projection_worker(timeout=1))
        self.assertEqual(worker.join_calls, [])

    def test_join_budget_includes_time_waiting_for_lifecycle_lock(self):
        worker = FakeThread()
        worker.alive = True
        with patch.object(projection, "_PROJECTION_WORKER", worker), \
             patch("time.monotonic", side_effect=[10.0, 10.0, 10.8]):
            self.assertFalse(projection.stop_projection_worker(timeout=1))
        self.assertAlmostEqual(worker.join_calls[0], 0.2)


class PeriodicLifecycleTests(RuntimeContextTestCase):
    def setUp(self):
        super().setUp()
        self.assertIsNotNone(periodic, "periodic lifecycle owner must exist")
        self.owner = periodic.PeriodicThread("test-producer")

    def tearDown(self):
        support.CONTEXT, support.ADMITTED = None, False

    def test_disabled_live_thread_is_not_reported_as_running(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
        status = self.owner.status(enabled=False)
        self.assertTrue(status["alive"])
        self.assertFalse(status["running"])
        self.assertEqual(status["state"], "disabled")

    def test_idle_and_working_are_distinct(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
        self.assertEqual(self.owner.status(enabled=True)["state"], "idle")
        self.owner.work_started()
        self.assertEqual(self.owner.status(enabled=True)["state"], "running")
        self.owner.work_finished()
        self.assertEqual(self.owner.status(enabled=True)["state"], "idle")

    def test_unexpected_thread_exit_reports_stopped_and_can_restart(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
            old = self.owner._thread
            old.alive = False
            self.assertEqual(self.owner.status(enabled=True)["state"], "stopped")
            self.assertTrue(self.owner.start(lambda: None))
        self.assertIsNot(old, self.owner._thread)

    def test_failed_thread_start_can_retry(self):
        class FailsOnce(FakeThread):
            def start(self):
                raise RuntimeError("cannot start")
        with patch("threading.Thread", FailsOnce):
            with self.assertRaises(RuntimeError):
                self.owner.start(lambda: None)
        self.assertFalse(self.owner.status(enabled=True)["started"])
        with patch("threading.Thread", FakeThread):
            self.assertTrue(self.owner.start(lambda: None))

    def test_web_mode_never_creates_thread_or_registers_handlers(self):
        support.CONTEXT = types.SimpleNamespace(executes=False)
        calls = []
        with patch("threading.Thread", side_effect=AssertionError("web thread started")):
            self.assertFalse(self.owner.start(lambda: None, before_start=lambda: calls.append("register")))
        self.assertEqual(calls, [])

    def test_managed_startup_can_create_idle_thread_but_cannot_execute(self):
        support.CONTEXT, support.ADMITTED = types.SimpleNamespace(executes=True), False
        with patch("threading.Thread", FakeThread):
            self.assertTrue(self.owner.start(lambda: None))
        self.assertEqual(self.owner.status(enabled=True)["state"], "blocked")

    def test_stop_timeout_keeps_stop_event_and_prevents_duplicate_thread(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
            original = self.owner._thread
            self.assertFalse(self.owner.stop(0))
            self.assertFalse(self.owner.start(lambda: None))
        self.assertIs(self.owner._thread, original)
        self.assertTrue(self.owner.stop_event.is_set())
        self.assertEqual(self.owner.status(enabled=True)["state"], "stopping")

    def test_stop_current_thread_preserves_reference(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
        with patch("threading.current_thread", return_value=self.owner._thread):
            self.assertFalse(self.owner.stop(0))
        self.assertIsNotNone(self.owner._thread)

    def test_already_stopped_is_idempotent_success(self):
        self.assertTrue(self.owner.stop(0))
        self.assertTrue(self.owner.stop(0))

    def test_stop_cannot_report_success_if_concurrent_restart_occurs(self):
        with patch("threading.Thread", FakeThread):
            self.owner.start(lambda: None)
            original = self.owner._thread
            def join(timeout):
                original.alive = False
                self.assertTrue(self.owner.start(lambda: None))
            original.join = join
            self.assertFalse(self.owner.stop(1))
        self.assertTrue(self.owner.status(enabled=True)["alive"])


CASES = (
    ("core.accounts.token_refresh", "start_periodic_refresher", "stop_periodic_refresher"),
    ("core.codex.token_refresh_service", "start_periodic_refresher", "stop_periodic_refresher"),
    ("core.accounts.deactivation.mail_scan", "start_periodic_scanner", "stop_periodic_scanner"),
    ("core.accounts.auth_context_cleanup", "start_periodic_cleanup", "stop_periodic_cleanup"),
    ("core.operations.retention", "start_periodic_cleanup", "stop_periodic_cleanup"),
    ("core.integrations.sub2api.jobs", "start_periodic_sync", "stop_periodic_sync"),
    ("core.integrations.sub2api.monitor", "start_periodic_monitor", "stop_periodic_monitor"),
    ("core.integrations.c2a.monitor", "start_periodic_monitor", "stop_periodic_monitor"),
)


class PeriodicModuleTests(RuntimeContextTestCase):
    def test_monitor_start_failure_returns_false_and_logs_the_original_failure(self):
        service = load("core.integrations.sub2api.monitor")
        with patch.object(service._SCHEDULER, "start", side_effect=RuntimeError("synthetic_start_failure")):
            with self.assertLogs("core.integrations.sub2api.monitor", level="ERROR") as logged:
                self.assertFalse(service.start_periodic_monitor())
        self.assertIn("synthetic_start_failure", "\n".join(logged.output))

    def test_all_periodic_modules_expose_truthful_bounded_lifecycle(self):
        support.CONTEXT, support.ADMITTED = types.SimpleNamespace(executes=True), False
        try:
            for module_name, start_name, stop_name in CASES:
                with self.subTest(module=module_name):
                    service = load(module_name)
                    self.assertTrue(callable(getattr(service, stop_name, None)),
                                    "a real bounded stop hook must exist")
                    self.assertTrue(callable(getattr(service, "scheduler_status", None)))
                    with ExitStack() as stack:
                        stack.enter_context(patch.object(
                            service, "_SCHEDULER", periodic.PeriodicThread(service._SCHEDULER.name)))
                        stack.enter_context(patch("threading.Thread", FakeThread))
                        for register in ("_register_worker", "register_handler"):
                            if hasattr(service, register):
                                stack.enter_context(patch.object(service, register))
                        stack.enter_context(patch("core.operations.task_gateway.register_operation_handler"))
                        self.assertTrue(getattr(service, start_name)())
                        self.assertFalse(getattr(service, start_name)())
                        self.assertTrue(service.scheduler_status()["alive"])
                        self.assertFalse(getattr(service, stop_name)(timeout=0))
                        self.assertTrue(service.scheduler_status()["alive"])
                        self.assertTrue(service.scheduler_status()["stopping"])
                        self.assertFalse(getattr(service, start_name)())
                        service._SCHEDULER._thread.exit_on_join = True
                        self.assertTrue(getattr(service, stop_name)(timeout=1))
                        self.assertFalse(service.scheduler_status()["alive"])
        finally:
            support.CONTEXT, support.ADMITTED = None, False

    def test_managed_startup_has_no_synchronous_cleanup_or_enqueue(self):
        support.CONTEXT, support.ADMITTED = types.SimpleNamespace(executes=True), False
        try:
            for module_name, start_name, work_name in (
                ("core.accounts.auth_context_cleanup", "start_periodic_cleanup", "cleanup_once"),
                ("core.integrations.sub2api.jobs", "start_periodic_sync", "enqueue_due"),
            ):
                with self.subTest(module=module_name):
                    service = load(module_name)
                    with ExitStack() as stack:
                        stack.enter_context(patch.object(
                            service, "_SCHEDULER", periodic.PeriodicThread(service._SCHEDULER.name)))
                        stack.enter_context(patch("threading.Thread", FakeThread))
                        stack.enter_context(patch("core.operations.task_gateway.register_operation_handler"))
                        work = stack.enter_context(patch.object(service, work_name))
                        self.assertTrue(getattr(service, start_name)())
                        work.assert_not_called()
        finally:
            support.CONTEXT, support.ADMITTED = None, False



if __name__ == "__main__":
    unittest.main(verbosity=2)
