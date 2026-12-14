# -*- coding: utf-8 -*-
"""Account/email-bound immutable device evidence, using real isolated PostgreSQL."""

import importlib
import os
from unittest.mock import patch

from cryptography.fernet import Fernet

from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import device_snapshots_row_facts1
from tests.storage.device_snapshots_devicesnapshotstoretests_cases1 import DeviceSnapshotStoreTestsCases1
from tests.storage.device_snapshots_devicesnapshotstoretests_cases2 import DeviceSnapshotStoreTestsCases2
from tests.storage.device_snapshots_devicesnapshotstoretests_cases3 import DeviceSnapshotStoreTestsCases3


class DeviceSnapshotStoreTests(
    DeviceSnapshotStoreTestsCases1, DeviceSnapshotStoreTestsCases2, DeviceSnapshotStoreTestsCases3, PostgresTestCase
):
    def setUp(self):
        self.store = importlib.import_module("core.storage.accounts.device_snapshots")
        key = patch.dict(
            os.environ,
            {
                "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode(),
            },
        )
        key.start()
        self.addCleanup(key.stop)
        device_snapshots_row_facts1.setUp_init_1()
        self.email = "snapshot@example.test"
        self.account_id = record_fixtures.create_account({"email": self.email})
        self.snapshot = {
            "capture_kind": "registration",
            "operation": "registration",
            "registration_driver": "protocol",
            "profile_driver": "protocol",
            "profile_source": "upstream_generated",
            "kernel_build": {"revision": "fixture-revision", "dependency_lock": "fixture-lock"},
            "generator_version": "generator-fixture",
            "device_id": "device-fixture",
            "emulation": "chrome146",
            "raw_payload": {
                "screen": "2560x1440",
                "device_memory": 8,
                "timezone_offset": -480,
                "empty_hint": "",
                "optional": None,
                "nested": [{"window_outer_width": 0, "ratio": 1.25}],
            },
            "captured_fields": ["screen", "device_memory", "timezone_offset", "empty_hint", "optional", "nested"],
            "http_observation": {
                "scope": {"site": "chatgpt.com", "request_kind": "authenticate"},
                "headers": {
                    "User-Agent": {"status": "sent_value", "value": "UA-fixture"},
                    "Sec-CH-UA-Model": {"status": "sent_empty", "value": ""},
                    "Sec-CH-UA-Arch": {"status": "not_sent"},
                    "Sec-CH-UA-Bitness": {"status": "unobserved"},
                },
            },
            "vm_observation": {"screen": {"width": 2560}, "webgl_vendor": "Actual GPU"},
            "captured_at": "2026-11-28T02:03:04+00:00",
            "observation_status": "partial",
        }
