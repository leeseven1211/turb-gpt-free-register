"""Contract tests: fake external locks/PG only; no application imports or DB."""
from __future__ import annotations
import importlib.util
import logging
import os
from pathlib import Path
import sys
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[2] / 'core/runtime/instance_owner.py'
owner_module = None
if SOURCE.exists():
    spec = importlib.util.spec_from_file_location('candidate_instance_owner', SOURCE)
    owner_module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = owner_module
    spec.loader.exec_module(owner_module)

class Result:
    def __init__(self, value, backend_pid): self.row = (value, backend_pid)
    def fetchone(self): return self.row

class FakeConnection:
    def __init__(self, acquire=True, autocommit=True):
        self.autocommit = autocommit
        self.closed = False
        self.acquire = acquire
        self.probe = True
        self.calls = []
        self.close_count = 0
        self.backend_pid = 123
        self.probe_entered = threading.Event()
        self.probe_release = None
        self.close_failure = False
    def execute(self, sql, params=()):
        self.calls.append((sql, params))
        if 'pg_try_advisory_lock' in sql: return Result(self.acquire, self.backend_pid)
        if 'pg_locks' in sql:
            self.probe_entered.set()
            if self.probe_release is not None: self.probe_release.wait(2)
            if isinstance(self.probe, Exception): raise self.probe
            return Result(self.probe, self.backend_pid)
        raise AssertionError('Unexpected SQL: '+sql)
    def close(self):
        self.close_count += 1
        if self.close_failure: raise OSError('private-dsn')
        self.closed = True

class FakeFileLease:
    live = {}
    all = []
    def __init__(self, path):
        self.path = path
        self.held = False
        self.releases = 0
        self.metadata = []
        self.all.append(self)
    def acquire(self):
        if self.path in self.live: raise owner_module.OwnerError('owner_file_busy')
        self.live[self.path] = self
        self.held = True
    def write_metadata(self, value): self.metadata.append(value)
    def close(self):
        if self.held:
            self.releases += 1
            assert self.live.get(self.path) is self
            del self.live[self.path]
            self.held = False


class TwoProbes(FakeConnection):
    def __init__(self):
        super().__init__()
        self.entered = [threading.Event(), threading.Event()]
        self.release = [threading.Event(), threading.Event()]
        self.index = 0

    def execute(self, sql, params=()):
        if 'pg_locks' in sql and self.index < len(self.entered):
            index = self.index
            self.index += 1
            self.entered[index].set()
            if not self.release[index].wait(2):
                raise TimeoutError()
        return super().execute(sql, params)


def close_autocommit_if_needed(conn):
    if conn.autocommit:
        conn.closed = True
