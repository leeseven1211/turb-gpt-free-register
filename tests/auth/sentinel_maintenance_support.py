"""Offline WebUI maintenance checks use a separate candidate cache only."""
from __future__ import annotations

import hashlib
import io
import json
import subprocess
import sys
import threading
import time
import os
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch

import pytest

from core.auth.protocol.sentinel_assets import SentinelAssetManager
from tests.storage_support import isolation, sentinel_maintenance_facts as sentinel_facts
from tests.support_pg import database_available, drop_schema, temporary_schema_name


_MAINTENANCE_NATIVE_OWNER = None
_RETAINED_MAINTENANCE_NATIVE_OWNERS = {}


class _MaintenanceNativeOwner:
    """Keep every pytest patch and schema until the original native actors close."""

    def __init__(self, monkeypatch, *, schema, previous_schema, tmp_path, tmp_path_factory):
        from tests.support_settlement import NativeSettlementFixture

        self.native = NativeSettlementFixture(timeout=10)
        self.monkeypatch = monkeypatch
        self.original_undo = monkeypatch.undo
        self.registries = ExitStack()
        self.schema = schema
        self.previous_schema = previous_schema
        self.tmp_path = tmp_path
        self.tmp_path_factory = tmp_path_factory
        self.previous_retention_policy = tmp_path_factory._retention_policy
        # pytest owns tmp_path's finalizer outside monkeypatch. Preserve the
        # original cache/log directory if native teardown aborts after the call.
        tmp_path_factory._retention_policy = "all"
        self.closed = False
        # Direct assignment deliberately stays outside the undo journal. The
        # pytest monkeypatch finalizer must use this same gate for body patches.
        monkeypatch.undo = self.close
        _RETAINED_MAINTENANCE_NATIVE_OWNERS[id(self)] = self

    def close(self):
        global _MAINTENANCE_NATIVE_OWNER
        from tests.support_settlement import NativeSettlementAbort

        if self.closed:
            return
        failures = []
        try:
            deadline = time.monotonic() + self.native.timeout
            while True:
                workers = tuple(_WORKERS)
                for consumer, thread in workers:
                    thread.join(timeout=max(0.0, deadline - time.monotonic()))
                    assert not thread.is_alive(), "maintenance Worker still owns original dependencies"
                if tuple(_WORKERS) == workers:
                    break
                assert time.monotonic() < deadline, "maintenance Worker cohort did not stop"
            failures = [failure for consumer, _thread in workers for failure in consumer.failures]
            # This also runs if start() raised: dependencies cannot unwind while
            # a partially started carrier or an original execution remains.
            self.native.close()
            _WORKERS.clear()
            drop_schema(self.schema)
            if self.previous_schema is None:
                os.environ.pop("TURB_DB_SCHEMA", None)
            else:
                os.environ["TURB_DB_SCHEMA"] = self.previous_schema
            isolation.reset_cache()
            self.registries.close()
            self.original_undo()
            self.tmp_path_factory._retention_policy = self.previous_retention_policy
        except BaseException as error:
            _RETAINED_MAINTENANCE_NATIVE_OWNERS[id(self)] = self
            raise NativeSettlementAbort("maintenance native dependencies retained; teardown refused") from error
        self.closed = True
        _RETAINED_MAINTENANCE_NATIVE_OWNERS.pop(id(self))
        _MAINTENANCE_NATIVE_OWNER = None
        assert not failures, failures


@pytest.fixture(autouse=True)
def isolated_maintenance_database(monkeypatch, tmp_path, tmp_path_factory):
    """维护队列与真实结算载体共用原 schema；下载与子进程保持离线替身。"""
    global _MAINTENANCE_NATIVE_OWNER
    from tests.support_settlement import NativeSettlementAbort

    if _MAINTENANCE_NATIVE_OWNER is not None or _RETAINED_MAINTENANCE_NATIVE_OWNERS:
        raise NativeSettlementAbort("previous maintenance native owner remains; new schema refused")
    if not database_available():
        pytest.skip("需要本机 PostgreSQL 测试库")
    previous = os.environ.get("TURB_DB_SCHEMA")
    schema = temporary_schema_name("sentinel_maintenance")
    monkeypatch.setenv("TURB_DB_SCHEMA", schema)
    sentinel_facts.prepare_database(monkeypatch, schema)
    from core.maintenance import sentinel
    from core.operations import task_gateway, run_log

    monkeypatch.setattr(sentinel, "_SERVICE_INSTANCES", {})
    monkeypatch.setattr(sentinel, "_CACHE_DIRECTORY", None)
    monkeypatch.setattr(run_log, "_LOG_ROOT", tmp_path / "logs")
    monkeypatch.setattr(run_log, "_TASK_LOG_ROOT", tmp_path / "logs" / "tasks")
    _WORKERS.clear()
    owner = _MaintenanceNativeOwner(monkeypatch, schema=schema, previous_schema=previous,
                                    tmp_path=tmp_path, tmp_path_factory=tmp_path_factory)
    _MAINTENANCE_NATIVE_OWNER = owner
    try:
        # 保留原注册表对象，替身随本次 Worker 的资源一起归还。
        for name in ("_DISPATCH_HANDLERS", "_DISPATCH_CAPACITY_HANDLERS", "_OPERATION_HANDLERS",
                     "_OPERATION_HANDLER_ALLOWLISTS", "_OPERATION_ACTIONS", "_OPERATION_ACTION_SOURCES"):
            owner.registries.enter_context(patch.dict(getattr(task_gateway, name), clear=True))
        owner.native.start()
        yield
    finally:
        owner.close()


VERSION = "20260810913b"
SDK = b"var SentinelSDK=function(t){var E=new O;t.init=init,t.token=je,t}({});"
URL = f"https://sentinel.openai.com/sentinel/{VERSION}/sdk.js"
LOADER = f'var src="{URL}";'.encode()


class Response(io.BytesIO):
    status = 200
    headers = {"Content-Type": "application/javascript"}

    def geturl(self):
        return None


class Opener:
    def __init__(self, replies=()):
        self.replies = list(replies)

    def open(self, request, timeout):
        if not self.replies:
            raise AssertionError("Unexpected network access")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Response(reply)


_WORKERS = []


class WorkerConsumer:
    """Explicitly consume the persisted Run through the production gateway.

    start_check() cannot call this helper. Tests choose when a Worker becomes
    available, and the real gateway owns claim, permit, handler and settlement.
    """
    def __init__(self, maintenance=None):
        self.maintenance = maintenance
        self.results = []
        self.failures = []
        self.execution = None

    def finish(self, *, wait_for_release=True):
        from core.maintenance import sentinel
        from core.operations import task_gateway
        from core.storage.operations import sentinel_checks, store

        assert self.maintenance is not None
        active = sentinel_checks.active_check(sentinel._cache_key(self.maintenance))
        assert active is not None, "Worker must consume an accepted durable Run"
        sentinel.register_handler()
        owner = _MAINTENANCE_NATIVE_OWNER
        assert owner is not None and not owner.closed
        fixture = owner.native
        with fixture._condition:
            prior_contexts = set(fixture.contexts)
        # The owner retains this patch even if execution or its exact wait
        # raises; only proven native closure may restore get_service.
        owner.monkeypatch.setattr(sentinel, "get_service", lambda: self.maintenance)
        result = sentinel_facts.execute_check(sentinel._TASK_TYPE, active["run_id"])
        with fixture._condition:
            admitted = [execution for key, execution in fixture.contexts.items()
                        if key not in prior_contexts
                        and int(execution.claimed_run["id"]) == int(active["run_id"])]
        assert len(admitted) == 1, "Worker must own exactly one new original admission"
        self.execution = admitted[0]
        if wait_for_release:
            fixture.wait_for_execution_released(self.execution)
        self.results.append(result)
        terminal = sentinel_facts.operation_run(active["run_id"])
        assert terminal["status"] in {"success", "failed", "cancelled"}, (result, terminal)
        assert not (terminal.get("result_summary") or {}).get("running"), terminal
        return result

    def wait_for_release(self):
        assert self.execution is not None, "Worker has not consumed a durable Run"
        owner = _MAINTENANCE_NATIVE_OWNER
        assert owner is not None and not owner.closed
        owner.native.wait_for_execution_released(self.execution)

    def start(self):
        def run():
            try:
                self.finish()
            except BaseException as error:
                self.failures.append(error)
        thread = threading.Thread(target=run, name="test-sentinel-worker", daemon=True)
        _WORKERS.append((self, thread))
        thread.start()
        return thread


def service(cache, *, replies=(), builtin=SDK, version=VERSION, worker=None, clock=None):
    from core.maintenance.sentinel import SentinelMaintenanceService

    path = cache.parent / "builtin.js"
    path.write_bytes(builtin)
    assets = SentinelAssetManager(cache, opener=Opener(replies))
    maintenance = SentinelMaintenanceService(
        manager=assets, builtin_path=path, builtin_version=version,
        clock=clock or (lambda: 1700000000.0),
    )
    if worker is not None:
        worker.maintenance = maintenance
    return maintenance


def _wait_until_check_finishes(maintenance, timeout=2):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        result = maintenance.status()
        if not result["running"]:
            # Business status may publish before the native permit releases.
            # Await the original consumer exit within this same wait budget.
            for consumer, thread in tuple(_WORKERS):
                if consumer.maintenance is maintenance:
                    thread.join(timeout=max(0.0, deadline - time.monotonic()))
                    assert not thread.is_alive(), "maintenance Worker did not finish its original release wait"
                    assert not consumer.failures, consumer.failures
            return result
        threading.Event().wait(0.005)
    return maintenance.status()


def current_owner():
    return _MAINTENANCE_NATIVE_OWNER


def workers():
    return _WORKERS
