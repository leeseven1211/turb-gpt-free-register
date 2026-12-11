"""后台队列路径及工作线程停止、状态边界。"""
from __future__ import annotations
from pathlib import Path
import tempfile
import threading
from unittest.mock import patch
from core.proxy import pool_v2
from tests.runtime.support_aux_lifecycle import ProductModuleTests, FakeThread


class QueuePathTests(ProductModuleTests):
    def scope(self, path):
        return self.product_scope("core/sms/provider.py", [
            "configure_cancel_queue_path", "_load_cancel_queue_locked", "_save_cancel_queue_locked",
        ], {
            "_CANCEL_QUEUE_LOCK": threading.RLock(),
            "_CANCEL_QUEUE_PATH": Path(path),
            "_CANCEL_QUEUE_INITIALIZED": False,
            "_CANCEL_QUEUE_ERROR": None,
        })[0]

    def test_relative_path_is_rejected_before_any_file_access(self):
        scope = self.scope("/tmp/legacy/sms.json")
        with self.assertRaisesRegex(ValueError, "absolute"):
            scope["configure_cancel_queue_path"]("logs/sms.json")
        self.assertEqual(scope["_CANCEL_QUEUE_PATH"], Path("/tmp/legacy/sms.json"))

    def test_bootstrap_setter_is_absolute_idempotent_and_does_not_create_files(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder).resolve() / "stable" / "sms_cancel_queue.json"
            scope = self.scope("/tmp/legacy/sms.json")
            scope["configure_cancel_queue_path"](target)
            scope["configure_cancel_queue_path"](target)
            self.assertEqual(scope["_CANCEL_QUEUE_PATH"], target)
            self.assertFalse(target.parent.exists())
            self.assertFalse(scope["_CANCEL_QUEUE_INITIALIZED"])

    def test_first_read_freezes_path_even_when_queue_file_is_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "sms_cancel_queue.json"
            scope = self.scope(target)
            self.assertEqual(scope["_load_cancel_queue_locked"](), [])
            self.assertTrue(scope["_CANCEL_QUEUE_INITIALIZED"])
            scope["configure_cancel_queue_path"](target)
            with self.assertRaisesRegex(RuntimeError, "initialized"):
                scope["configure_cancel_queue_path"](Path(folder) / "other.json")

    def test_first_write_freezes_path(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "sms_cancel_queue.json"
            scope = self.scope(target)
            scope["os"] = __import__("os")
            scope["_save_cancel_queue_locked"]([])
            self.assertTrue(scope["_CANCEL_QUEUE_INITIALIZED"])
            with self.assertRaisesRegex(RuntimeError, "initialized"):
                scope["configure_cancel_queue_path"](Path(folder) / "other.json")

    def test_default_path_is_preserved_until_explicitly_configured(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / "legacy_sms.json"
            original.write_text('{"items":[{"activation_id":"test-order"}]}')
            scope = self.scope(original)
            self.assertEqual(scope["_load_cancel_queue_locked"](), [{"activation_id": "test-order"}])
            self.assertEqual(scope["_CANCEL_QUEUE_PATH"], original)


class StopTests(ProductModuleTests):
    CASES = (
        ("core/email/email_butler/usage_reports.py", "stop_worker", "_worker", "_worker_lock", "_stop"),
        ("core/email/email_butler/service_facts.py", "stop_worker", "_worker", "_lock", "_stop"),
        ("core/sms/provider.py", "stop_cancel_worker", "_CANCEL_WORKER", "_CANCEL_WORKER_LOCK", "_CANCEL_STOP"),
    )
    def scope(self, case, thread):
        file, function, worker, lock, stop = case
        scope, _ = self.product_scope(file, [function], {
            worker: thread, lock: threading.RLock(), stop: threading.Event(),
            "_CANCEL_WAKE_EVENT": threading.Event(),
        })
        return scope

    def test_current_thread_cannot_be_reported_as_stopped(self):
        for case in self.CASES:
            thread = FakeThread()
            scope = self.scope(case, thread)
            with self.subTest(file=case[0]), patch("threading.current_thread", return_value=thread):
                self.assertFalse(scope[case[1]](0))
                self.assertEqual(thread.joins, [])
                self.assertIs(scope[case[2]], thread)

    def test_zero_budget_never_gets_a_minimum_join_delay(self):
        for case in self.CASES:
            thread = FakeThread()
            scope = self.scope(case, thread)
            with self.subTest(file=case[0]):
                self.assertFalse(scope[case[1]](0))
                self.assertEqual(thread.joins, [0.0])
                self.assertIs(scope[case[2]], thread)

    def test_budget_includes_waiting_for_lifecycle_lock(self):
        for case in self.CASES:
            thread = FakeThread()
            scope = self.scope(case, thread)
            with self.subTest(file=case[0]), patch("time.monotonic", side_effect=[10, 10.4, 10.8]):
                self.assertFalse(scope[case[1]](1))
                self.assertAlmostEqual(thread.joins[0], 0.2)

    def test_concurrent_restart_never_reports_stopped(self):
        for case in self.CASES:
            old = FakeThread()
            new = FakeThread()
            scope = self.scope(case, old)
            def restart():
                old.alive = False
                scope[case[2]] = new
            old.on_join = restart
            with self.subTest(file=case[0]):
                self.assertFalse(scope[case[1]](1))
                self.assertIs(scope[case[2]], new)

    def test_proxy_stop_fences_restart_during_join(self):
        old = FakeThread()
        self.proxy_workers(old)
        scope, role = self.product_scope("core/proxy/pool.py", ["stop"])
        role["allowed"] = True
        def restart():
            old.alive = False
            pool_v2.start()
        old.on_join = restart
        with patch.object(pool_v2, "_configured_states", side_effect=AssertionError("停止期间启动了新线程")):
            self.assertTrue(scope["stop"](1))
        self.assertEqual(1, len(old.joins))
        self.assertFalse(pool_v2.running())


class StatusTests(ProductModuleTests):
    def test_email_status_is_local_and_distinguishes_stopping(self):
        for file, lock in (
            ("core/email/email_butler/usage_reports.py", "_worker_lock"),
            ("core/email/email_butler/service_facts.py", "_lock"),
        ):
            stop = threading.Event()
            scope, _ = self.product_scope(file, ["worker_runtime_status"], {
                "_worker": FakeThread(), lock: threading.RLock(), "_stop": stop,
            })
            with self.subTest(file=file):
                before = scope["worker_runtime_status"]()
                self.assertTrue(before["alive"])
                self.assertEqual(before["state"], "running")
                stop.set()
                after = scope["worker_runtime_status"]()
                self.assertTrue(after["stopping"])
                self.assertEqual(after["state"], "stopping")

    def test_proxy_status_is_local_without_inventory_queries(self):
        self.proxy_workers(FakeThread(), FakeThread(False))
        scope, _ = self.product_scope("core/proxy/pool.py", ["worker_status"])
        result = scope["worker_status"]()
        self.assertTrue(result["alive"])
        self.assertEqual(result["workers_alive"], 1)

    def test_sms_queue_read_error_is_unhealthy_not_idle(self):
        scope, _ = self.product_scope("core/sms/provider.py", ["cancel_worker_status"], {
            "_CANCEL_WORKER": None, "_CANCEL_WORKER_LOCK": threading.RLock(),
            "_CANCEL_QUEUE_LOCK": threading.RLock(), "_CANCEL_STOP": threading.Event(),
            "_load_cancel_queue_locked": lambda: [],
            "_CANCEL_QUEUE_ERROR": "sms_cancel_queue_unavailable",
        })
        result = scope["cancel_worker_status"]()
        self.assertEqual(result["state"], "error")
        self.assertFalse(result["healthy"])
