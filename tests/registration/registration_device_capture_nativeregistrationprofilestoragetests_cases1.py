"""按场景拆分的回归用例；由原测试类组合并收集。"""

from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from copy import deepcopy
import os
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import Mock, patch
from cryptography.fernet import Fernet
import pytest
from core.accounts.device_capture import CaptureCollector
from core.kernels.protocol.protocol_oss_2.upstream import http_client_wreq
from core.kernels.protocol.protocol_oss_2.upstream.auth_flow import AuthFlow
from core.registration.protocol_oss_2 import lifecycle
from tests.registration.test_protocol_oss_2 import registration_run_context, run_flow, upstream
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_device_capture_dbfacts1


class NativeRegistrationProfileStorageTestsCases1:
    def test_default_save_still_updates_latest_authenticated_device(self):
        assert self.store.save_profile(
            self.account_id,
            self.email,
            {"device_id": "first-device"},
            origin="refresh_at",
        )
        assert self.store.save_profile(
            self.account_id,
            self.email,
            {"device_id": "new-device"},
            origin="password_reset",
        )
        stored = self.store.load_profile(self.account_id, self.email)
        assert stored["device_id"] == "new-device"
        assert stored["source"] == "password_reset"

    def test_registration_fill_preserves_existing_identity_and_ciphertext(self):
        original = {"device_id": "existing-device", "browser_profile": {"screen_width": 1234}}
        assert self.store.save_profile(self.account_id, self.email, original, origin="refresh_at")
        before = (
            registration_device_capture_dbfacts1.facts_registration_fill_preserves_existing_identity_and_ciphertext_1(
                self.account_id
            )
        )
        assert (
            self.store.save_profile(
                self.account_id,
                self.email,
                {"device_id": "native-device"},
                origin="registration_native",
                overwrite=False,
            )
            is False
        )
        after = (
            registration_device_capture_dbfacts1.facts_registration_fill_preserves_existing_identity_and_ciphertext_2(
                self.account_id
            )
        )
        assert after == before
        assert self.store.load_profile(self.account_id, self.email)["device_id"] == "existing-device"

    def test_concurrent_registration_fill_keeps_one_complete_identity(self):
        ready = Barrier(2)

        def save(device_id):
            ready.wait(timeout=10)
            return self.store.save_profile(
                self.account_id,
                self.email,
                {"device_id": device_id, "browser_profile": {"user_agent": device_id}},
                origin="registration_native",
                overwrite=False,
            )

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(save, ("native-first", "native-second")))
        assert sorted(results) == [False, True]
        stored = self.store.load_profile(self.account_id, self.email)
        assert stored["device_id"] in {"native-first", "native-second"}
        assert stored["browser_profile"]["user_agent"] == stored["device_id"]
