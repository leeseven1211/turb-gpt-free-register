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

from tests.storage_support import instance_owner_offline as owner_offline
from tests.storage_support.instance_owner_offline import (
    owner_module, FakeConnection, FakeFileLease, TwoProbes,
)

from tests.runtime.instance_owner_instanceownertests_cases1 import InstanceOwnerTestsCases1
from tests.runtime.instance_owner_instanceownertests_cases2 import InstanceOwnerTestsCases2
from tests.runtime.instance_owner_instanceownertests_cases3 import InstanceOwnerTestsCases3

class InstanceOwnerTests(InstanceOwnerTestsCases1, InstanceOwnerTestsCases2, InstanceOwnerTestsCases3, unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(owner_module, 'Execution owner candidate is not implemented')
        FakeFileLease.live.clear(); FakeFileLease.all.clear()
        self.owners = []
        self.connections = []
    def tearDown(self):
        for connection in self.connections:
            if connection.probe_release: connection.probe_release.set()
            connection.close_failure = False
        for owner in self.owners: owner.close(timeout=1)
    def make(self, *, connection=None, connector=None, on_lost=None, **kwargs):
        conn = connection or FakeConnection(); self.connections.append(conn)
        calls = []
        def connect():
            calls.append(True)
            return connector() if connector else conn
        owner = owner_module.ExecutionOwner(mode=kwargs.pop('mode','worker'), instance_id='fixture', schema='test_fixture',
            stable_dir=Path('/stable/fixture'), connect_dedicated=connect,
            file_lock_factory=FakeFileLease,
            identity_provider=lambda: owner_module.OwnerIdentity('host-fixture', os.getpid(), 'start-fixture', 'nonce-fixture'),
            on_lost=on_lost or (lambda: None), monitor_interval=kwargs.pop('monitor_interval', 100),
            probe_timeout=kwargs.pop('probe_timeout', 300), **kwargs)
        self.owners.append(owner)
        return owner, conn, calls


if __name__=='__main__': unittest.main(verbosity=2)
