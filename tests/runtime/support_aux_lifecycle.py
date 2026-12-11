"""后台组件生命周期的线程替身和离线运行角色。"""
from __future__ import annotations
import threading
import unittest
from unittest.mock import patch
from core.email.email_butler import service_facts, usage_reports
from core.proxy import pool as proxy_pool
from core.runtime.context import RuntimeContext
from core.runtime import process
from core.sms import provider as sms_provider
from core.storage import postgres
from core.proxy import pool_v2


MODULES = {
    "core/email/email_butler/usage_reports.py": usage_reports,
    "core/email/email_butler/service_facts.py": service_facts,
    "core/proxy/pool.py": proxy_pool,
    "core/sms/provider.py": sms_provider,
}


class ProductModuleTests(unittest.TestCase):
    def setUp(self):
        for guard in (
            patch.object(postgres, "connect", side_effect=AssertionError("real database forbidden")),
            patch.object(threading, "Thread", side_effect=AssertionError("unexpected worker creation")),
            patch.object(sms_provider, "_http", side_effect=AssertionError("real SMS request forbidden")),
        ):
            guard.start()
            self.addCleanup(guard.stop)

    def product_scope(self, file, names, namespace=None):
        module = MODULES[file]
        for name in names:
            self.assertTrue(callable(getattr(module, name)), name)
        managed = {"allowed": False}
        web = RuntimeContext("web")
        worker = RuntimeContext("worker")
        worker.admission.unblock("startup")
        for guard in (
            patch.object(process, "get_runtime_context", side_effect=lambda: worker if managed["allowed"] else web),
            patch.object(process, "execution_admitted", side_effect=lambda: managed["allowed"]),
            patch.object(process, "execution_owner_valid", side_effect=lambda: managed["allowed"]),
        ):
            guard.start()
            self.addCleanup(guard.stop)
        for name, value in (namespace or {}).items():
            guard = patch.object(module, name, value, create=True)
            guard.start()
            self.addCleanup(guard.stop)
        # Mutations in restart/exit handoff cases target the actual product
        # global, whose original value is restored by the patches above.
        return vars(module), managed

    def product_function(self, file, name, namespace=None):
        scope, managed = self.product_scope(file, [name], namespace)
        return scope[name], managed, scope

    def proxy_workers(self, *workers):
        for name, value in (
            ("_WORKERS", list(workers)), ("_PRODUCERS", []), ("_MAINTENANCE", None),
            ("_STATES", {}), ("_STOP_CALLS", 0), ("_STOP", threading.Event()),
        ):
            self.enterContext(patch.object(pool_v2, name, value))
        self.enterContext(patch.object(proxy_pool, "_stop", threading.Event()))


class FakeThread:
    def __init__(self, alive=True):
        self.alive = alive
        self.joins = []
        self.name = "fake"
        self.on_join = None
    def is_alive(self):
        return self.alive
    def join(self, timeout=None):
        self.joins.append(timeout)
        if self.on_join:
            self.on_join()
