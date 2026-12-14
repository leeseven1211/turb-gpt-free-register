"""真实代理进程验收的测试装配、进程启动和身份核对。"""
from __future__ import annotations
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from unittest.mock import patch
from core.operations import run_log, settlement
from core.storage.operations import legacy_task_store, permits
from tests.support_pg import PostgresTestCase
from tests.operations.proxy_process_protocol import ROOT, ENTRY, _write, _sources
from tests.storage_support.operations_proxy_process import initialize_process_schema as _initialize
from tests.operations.proxy_process_ownership import OwnedProxyProcessCases


class ProxyProcessFixture(OwnedProxyProcessCases, PostgresTestCase):
    def setUp(self):
        super().setUp()
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()))
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        self.enterContext(patch.dict(os.environ, {
            "OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema,
        }))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        _initialize()
        artifact_root = os.getenv("PROXY_PROCESS_RECONCILIATION_ARTIFACTS")
        if artifact_root:
            Path(artifact_root).mkdir(parents=True, exist_ok=True)
        self.artifacts = Path(tempfile.mkdtemp(
            prefix="proxy-process-", dir=artifact_root,
        ))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", self.artifacts / "logs"))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", self.artifacts / "logs/tasks"))
        _write(self.artifacts / "source-before.json", _sources())
        self._install_owned_cleanup()


    def _start(self, role, request):
        directory = self.artifacts / role
        directory.mkdir()
        request_path = directory / "request.json"
        _write(request_path, {**request, "role": role})
        env = {
            **os.environ, "PYTHON_DOTENV_DISABLED": "1", "SETTLEMENT_DB_TESTS": "1",
            "TURB_DB_SCHEMA": self.schema, "OPERATION_TASK_DB_SCHEMA": self.schema,
            "ACCOUNT_TASK_DB_SCHEMA": self.schema,
            "TASK_RUN_LOG_ROOT": str(self.artifacts / "logs"),
            "PYTHONPATH": str(ROOT),
        }
        output = (directory / "output.log").open("wb")
        self.addCleanup(output.close)
        process = subprocess.Popen(
            [sys.executable, str(ENTRY), "--child",
             str(request_path), str(directory)],
            cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.STDOUT,
        )
        entry = {
            "process": process, "directory": directory, "role": role,
            "process_start": permits._process_start(process.pid),
        }
        self._owned_processes.append(entry)
        _write(directory / "spawn.json", {
            "pid": process.pid, "process_start": entry["process_start"], "role": role,
        })
        return process, directory


    def _alive(self, process, owner):
        self.assertIsNone(process.poll())
        self.assertEqual(process.pid, owner["pid"])
        self.assertNotEqual(os.getpid(), owner["pid"])
        self.assertTrue(owner["process_start"])
        self.assertEqual(owner["process_start"], permits._process_start(process.pid))
        self.assertEqual("alive", permits.owner_liveness(owner))
