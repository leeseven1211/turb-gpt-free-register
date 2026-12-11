"""后台队列退出交接及 Web 角色的副作用边界。"""
from __future__ import annotations
import logging
import threading
import types
import unittest
from unittest.mock import patch
from core.proxy import pool as proxy_pool
from core.proxy import pool_v2
from tests.runtime.support_aux_lifecycle import ProductModuleTests, FakeThread


class SmsExitHandoffTests(ProductModuleTests):
    def scope(self, thread, items):
        return self.product_scope("core/sms/provider.py", [
            "_cancel_worker_loop", "start_cancel_worker", "stop_cancel_worker",
        ], {
            "_CANCEL_WORKER": thread, "_CANCEL_WORKER_LOCK": threading.RLock(),
            "_CANCEL_QUEUE_LOCK": threading.RLock(), "_CANCEL_STOP": threading.Event(),
            "_CANCEL_WAKE_EVENT": threading.Event(), "_CANCEL_EXITING": False,
            "_CANCEL_QUEUE_INITIALIZED": False, "_CANCEL_QUEUE_ERROR": None,
            "_load_cancel_queue_locked": lambda: items,
        })

    def test_empty_queue_exits_without_clearing_a_live_thread_reference(self):
        worker = FakeThread()
        scope, managed = self.scope(worker, [])
        managed["allowed"] = True
        scope["_cancel_worker_loop"]()
        self.assertIs(scope["_CANCEL_WORKER"], worker)
        self.assertTrue(scope["_CANCEL_EXITING"])
        self.assertFalse(scope["stop_cancel_worker"](0))

    def test_enqueue_start_waits_for_exiting_tail_before_replacing_worker(self):
        old = FakeThread()
        scope, managed = self.scope(old, [])
        managed["allowed"] = True
        scope["_CANCEL_EXITING"] = True
        new = FakeThread(alive=False)
        order = []
        def leave():
            order.append("old exited")
            old.alive = False
        old.on_join = leave
        def create(**kwargs):
            order.append("new created")
            self.assertFalse(old.is_alive())
            return new
        new.start = lambda: setattr(new, "alive", True)
        with patch("threading.Thread", side_effect=create):
            scope["start_cancel_worker"]()
        self.assertEqual(order, ["old exited", "new created"])
        self.assertIs(scope["_CANCEL_WORKER"], new)
        self.assertFalse(scope["_CANCEL_EXITING"])
        self.assertTrue(scope["_CANCEL_QUEUE_INITIALIZED"])

    def test_busy_worker_is_woken_and_never_replaced(self):
        old = FakeThread()
        scope, managed = self.scope(old, [])
        managed["allowed"] = True
        with patch("threading.Thread", side_effect=AssertionError("duplicate worker")):
            scope["start_cancel_worker"]()
        self.assertIs(scope["_CANCEL_WORKER"], old)
        self.assertEqual(old.joins, [])
        self.assertTrue(scope["_CANCEL_WAKE_EVENT"].is_set())

    def test_web_cannot_initialize_queue_or_create_worker(self):
        scope, _ = self.scope(None, [])
        with patch("threading.Thread", side_effect=AssertionError("web worker")):
            scope["start_cancel_worker"]()
        self.assertIsNone(scope["_CANCEL_WORKER"])
        self.assertFalse(scope["_CANCEL_QUEUE_INITIALIZED"])


class WebDiagnosticTests(ProductModuleTests):
    def test_proxy_diagnostic_fetches_and_releases_without_pool_start(self):
        from flask import Flask
        from core.proxy import provider, sources, supply
        from webui.routes.integrations import create_integrations_blueprint

        calls = []
        lease = types.SimpleNamespace(public_dict=lambda: {"exit_ip": "192.0.2.1"})
        source = types.SimpleNamespace(name="fake", label="Fake", options=lambda **kw: kw)

        def candidates(*args, **kwargs):
            calls.append(("fetch", kwargs["count"]))
            yield lease

        app = Flask("runtime-aux-diagnostic")
        app.register_blueprint(create_integrations_blueprint(
            types.SimpleNamespace(logger=logging.getLogger("runtime-aux-diagnostic"))))
        with patch.object(provider, "release_proxy", side_effect=lambda value, **kw: calls.append(("release", kw["reason"]))), \
                patch.object(sources, "get_source", return_value=source), \
                patch.object(supply, "fetch_candidates", side_effect=candidates), \
                patch.object(proxy_pool, "start", side_effect=AssertionError("diagnostic must not start pool")):
            response = app.test_client().post("/api/proxy-provider/test", json={"provider": "fake"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])
        self.assertEqual(calls, [("fetch", 1), ("release", "webui_test")])


class AuxiliaryBoundaryTests(ProductModuleTests):
    def test_email_web_start_and_dispatch_are_side_effect_free(self):
        for file in ("core/email/email_butler/usage_reports.py", "core/email/email_butler/service_facts.py"):
            for name in ("start_worker", "dispatch_once"):
                with self.subTest(file=file, name=name):
                    function, _, _ = self.product_function(file, name)
                    self.assertFalse(function())

    def test_email_stop_truth_retains_live_thread(self):
        for file, lock in (
            ("core/email/email_butler/usage_reports.py", "_worker_lock"),
            ("core/email/email_butler/service_facts.py", "_lock"),
        ):
            for alive in (True, False):
                with self.subTest(file=file, alive=alive):
                    thread = FakeThread(alive)
                    function, _, scope = self.product_function(file, "stop_worker", {
                        "_worker": thread, lock: threading.Lock(), "_stop": threading.Event(),
                    })
                    self.assertEqual(function(0), not alive)
                    self.assertEqual(scope["_worker"], thread if alive else None)

    def test_proxy_stop_has_one_budget_and_actual_truth(self):
        thread = FakeThread(True)
        self.proxy_workers(thread)
        function, _, _ = self.product_function("core/proxy/pool.py", "stop")
        self.assertFalse(function(0))
        self.assertTrue(pool_v2._STOP.is_set())
        self.assertTrue(proxy_pool._stop.is_set())
        self.assertEqual(thread.joins, [])


    def test_proxy_web_start_does_not_read_configuration(self):
        function, _, _ = self.product_function("core/proxy/pool.py", "start")
        self.assertIsNone(function())

    def test_proxy_web_acquire_fails_before_read_or_lease(self):
        function, _, _ = self.product_function("core/proxy/pool.py", "acquire")
        with self.assertRaisesRegex(RuntimeError, "web_execution_forbidden"):
            function()

    def test_sms_web_start_or_enqueue_cannot_spawn_or_touch_file(self):
        function, _, _ = self.product_function("core/sms/provider.py", "start_cancel_worker")
        self.assertIsNone(function())
        function, _, _ = self.product_function("core/sms/provider.py", "_enqueue_grizzly_cancel")
        with self.assertRaisesRegex(RuntimeError, "web_execution_forbidden"):
            function("fake-order")

    def test_sms_idle_is_healthy_but_pending_without_worker_is_not(self):
        function, _, scope = self.product_function("core/sms/provider.py", "cancel_worker_status", {
            "_CANCEL_WORKER": None, "_CANCEL_WORKER_LOCK": threading.Lock(),
            "_CANCEL_QUEUE_LOCK": threading.RLock(), "_CANCEL_STOP": threading.Event(),
            "_CANCEL_QUEUE_ERROR": None, "_load_cancel_queue_locked": lambda: [],
        })
        self.assertEqual(function()["state"], "idle")
        self.assertTrue(function()["healthy"])
        scope["_load_cancel_queue_locked"] = lambda: [{}]
        self.assertFalse(function()["healthy"])

    def test_sms_stop_timeout_retains_worker_and_reports_false(self):
        thread = FakeThread(True)
        function, _, scope = self.product_function("core/sms/provider.py", "stop_cancel_worker", {
            "_CANCEL_WORKER": thread, "_CANCEL_WORKER_LOCK": threading.Lock(),
            "_CANCEL_STOP": threading.Event(), "_CANCEL_WAKE_EVENT": threading.Event(),
        })
        self.assertFalse(function(0))
        self.assertIs(scope["_CANCEL_WORKER"], thread)


if __name__ == "__main__":
    unittest.main(verbosity=2)
