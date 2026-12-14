"""操作路由的鉴权、客户端和纯业务任务替身。"""
from __future__ import annotations
import logging
import unittest
from unittest.mock import patch
from flask import Flask
from core.operations import concurrency
from webui import runtime
from webui.routes import operations


class OperationRouteFixture(unittest.TestCase):
    def setUp(self):
        managed_retry = patch("core.bulk_operations.service.retry_managed_task", return_value=None)
        managed_retry.start()
        self.addCleanup(managed_retry.stop)
        aliases = patch.dict(concurrency._ALIASES)
        aliases.start()
        self.addCleanup(aliases.stop)
        concurrency.register_admission_alias("bulk_live_check", "live_check")


    def _client(self):
        app = Flask("operation-route-migration")
        context = runtime.WebUIContext(app, logging.getLogger("operation-route-migration"))
        app.register_blueprint(operations.create_operations_blueprint(context))
        return app.test_client()


    @staticmethod
    def _task(**overrides):
        task = {
            "id": 41,
            "task_type": "codex_retry",
            "source_system": "native_operations",
            "status": "failed",
            "result_summary": {},
            "next_actions": [{"action": "retry", "label": "重新执行"}],
            "runs": [],
        }
        task.update(overrides)
        return task
