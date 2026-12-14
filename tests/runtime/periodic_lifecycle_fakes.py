"""Periodic scheduling and lifecycle contracts; no real DB or threads."""
from __future__ import annotations

import importlib
import json
import threading
import types
import unittest
from contextlib import ExitStack, contextmanager
from unittest.mock import Mock, call, patch

from core.runtime import periodic, scheduler_state as scheduler, process
from core.storage.operations import projection
from core.storage import scheduler_state as scheduler_store

CONTEXT = None
ADMITTED = False
load = importlib.import_module


class RuntimeContextTestCase(unittest.TestCase):
    def setUp(self):
        super().setUp()
        self._runtime_patches = ExitStack()
        self.addCleanup(self._runtime_patches.close)
        self._runtime_patches.enter_context(patch.object(
            process, "get_runtime_context", lambda: CONTEXT))
        self._runtime_patches.enter_context(patch.object(
            process, "execution_admitted", lambda: ADMITTED))
        self._runtime_patches.enter_context(patch.object(scheduler.logger, "disabled", True))

    def tearDown(self):
        global CONTEXT, ADMITTED
        CONTEXT, ADMITTED = None, False
        super().tearDown()


class ScriptedStop:
    def __init__(self, on_wait=None):
        self.stopped = False
        self.waits = []
        self.on_wait = on_wait

    def is_set(self):
        return self.stopped

    def set(self):
        self.stopped = True

    def wait(self, seconds):
        self.waits.append(seconds)
        if self.on_wait:
            self.on_wait(self, len(self.waits))
        return self.stopped


class FakeThread:
    def __init__(self, *, target=None, name="fake", daemon=None, args=(), kwargs=None):
        self.target, self.name, self.args = target, name, args
        self.kwargs = kwargs or {}
        self.alive = False
        self.join_calls = []
        self.exit_on_join = False

    def start(self):
        self.alive = True

    def is_alive(self):
        return self.alive

    def join(self, timeout):
        self.join_calls.append(timeout)
        if self.exit_on_join:
            self.alive = False


class FakeDatabase:
    """Checks our SQL protocol; root must separately verify real PG semantics."""
    def __init__(self):
        self.entries = {"other": {"last_run_at": "2026-01-01T00:00:00", "run_count": 9}}
        self.calls = []
        self.transactions = []
        self.active = None
        self.row = None

    @contextmanager
    def connect(self):
        token = object()
        assert self.active is None
        self.active = token
        self.transactions.append(token)
        try:
            yield self
        finally:
            self.active = None

    @contextmanager
    def cursor(self):
        yield self

    def execute(self, sql, args=()):
        normalized = " ".join(sql.split())
        self.calls.append((self.active, normalized, args))
        if "pg_advisory_xact_lock" in normalized:
            self.row = (None,)
        elif normalized.startswith("SELECT"):
            self.row = (self.entries.get(args[0]), "object")
        elif normalized.startswith("INSERT"):
            pass
        elif "jsonb_set" in normalized:
            self.entries[args[0][0]] = json.loads(args[1])
        elif normalized.startswith("UPDATE") and "payload - " in normalized:
            self.entries.pop(args[0], None)
        else:
            raise AssertionError(f"Unexpected SQL: {normalized}")

    def fetchone(self):
        return self.row
