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


class InstanceOwnerTestsCases3:
    def test_public_status_has_process_identity_and_no_connection_material(self):
        owner, _, _ = self.make(); owner.start(); status=owner.status()
        self.assertEqual(status.identity.host,'host-fixture'); self.assertEqual(status.identity.pid,os.getpid())
        self.assertEqual(status.identity.process_start,'start-fixture'); self.assertEqual(status.identity.nonce,'nonce-fixture')
        self.assertEqual(status.schema,'test_fixture'); self.assertEqual(status.instance_id,'fixture')
        self.assertTrue(status.file_lock_held); self.assertGreater(status.last_verified_at,0)
        self.assertNotIn('postgres:',repr(status)); self.assertNotIn('connect_dedicated',repr(status))
