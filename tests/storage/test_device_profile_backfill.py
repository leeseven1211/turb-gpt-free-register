"""历史设备档案只允许从已绑当前账号的完整单一来源恢复。"""
import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage.accounts import device_profiles, protocol_sessions
from core.storage.accounts.device_profile_backfill import backfill_existing_profile
from tests.storage_support import device_profile_backfill as facts
from tests.storage_support import orm_account_setup, record_fixtures
from tests.storage_support.device_profiles import encrypted_device_payload
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class AccountDeviceBackfillTests(PostgresTestCase):
    def setUp(self):
        keys = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        keys.start()
        self.addCleanup(keys.stop)
        self.email = "history@example.test"
        self.account_id = record_fixtures.create_account({"email": self.email})
        self.profile = {
            "screen_width": 100, "screen_height": 100, "device_pixel_ratio": 1,
            "hardware_concurrency": 1, "device_memory": 1, "js_heap_size_limit": 1,
        }
        self.pair = {"device_id": "original", "browser_profile": self.profile}

    def recover(self):
        return backfill_existing_profile(self.account_id, self.email)

    def test_session_objects_are_never_stringified_into_the_long_term_profile(self):
        source = {
            **self.pair, "impersonate": [{"cookie": "private"}],
            "browser_profile": {**self.profile, "impersonate": {"token": "private"}},
        }
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, source))
        saved = self.recover()
        self.assertNotIn("private", str(saved))
        self.assertNotIn("impersonate", saved)
        self.assertEqual(saved["browser_profile"], self.profile)
        self.assertEqual(protocol_sessions.load_session(self.account_id, self.email), source)

    def test_session_precedes_legacy_and_does_not_export_session_secrets(self):
        legacy = {**self.pair, "device_id": "legacy"}
        record_fixtures.update_account(self.account_id, legacy)
        raw = {"cookies": ["private"], "url": "private", "access_token": "private",
               "proxy": "private", "trace": "private", "build_id": "private", "geo": "private"}
        source = {**self.pair, **raw, "browser_profile": {**self.profile, **raw}}
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, source))
        before = record_fixtures.snapshot_account(self.account_id)
        result = backfill_existing_profile(self.account_id, f" {self.email.upper()} ")
        self.assertEqual(result["source"], "session_backfill")
        self.assertEqual(result["profile_tier"], "backfilled")
        self.assertEqual(result["device_id"], "original")
        self.assertEqual(result["browser_profile"], self.profile)
        self.assertNotIn("private", str(result))
        self.assertEqual(record_fixtures.snapshot_account(self.account_id), before)
        self.assertEqual(protocol_sessions.load_session(self.account_id, self.email), source)
        encrypted = encrypted_device_payload(self.account_id)
        result["browser_profile"].clear()
        with query_count() as count, mapped_operations() as mapped:
            current = self.recover()
        self.assertEqual(count.count, 2)
        self.assertEqual(mapped["write"], [])
        self.assertEqual(current["browser_profile"], self.profile)
        self.assertEqual(encrypted_device_payload(self.account_id), encrypted)

    def test_session_missing_or_incomplete_recovers_one_complete_legacy_pair(self):
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, {"device_id": "other"}))
        raw = {**self.pair, "browser_profile": {**self.profile, "cookies": ["private"]}}
        record_fixtures.update_account(self.account_id, {"extra_json": raw})
        result = self.recover()
        self.assertEqual(result["device_id"], "original")
        self.assertEqual(result["browser_profile"], self.profile)
        self.assertEqual(result["source"], "legacy_extra_json")
        self.assertEqual(result["profile_tier"], "backfilled")

    def test_conflict_rust_placeholder_or_incomplete_legacy_pair_never_imported(self):
        for data in (
            {**self.pair, "extra_json": {**self.pair, "device_id": "other"}},
            {**self.pair, "registration_driver": "sentinel_rs"},
            {**self.pair, "extra_json": {"registration_driver": "rust"}},
            {"device_id": "partial", "extra_json": {"browser_profile": self.profile}},
            {**self.pair, "browser_profile": {**self.profile, "device_memory": True}},
            {**self.pair, "browser_profile": {**self.profile, "device_memory": 0}},
        ):
            with self.subTest(data=data):
                record_fixtures.update_account(self.account_id, {
                    "registration_driver": "", "browser_profile": None, "extra_json": {}, **data,
                })
                self.assertIsNone(self.recover())
                self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_legacy_extra_with_different_email_cannot_be_claimed(self):
        record_fixtures.update_account(self.account_id, {
            "extra_json": {**self.pair, "email": "foreign@example.test"},
        })
        self.assertIsNone(self.recover())
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_legacy_extra_with_conflicting_owner_cannot_be_claimed(self):
        record_fixtures.update_account(self.account_id, {
            "extra_json": {**self.pair, "account_id": self.account_id + 1},
        })
        self.assertIsNone(self.recover())
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_session_only_partial_or_invalid_fields_do_not_form_a_complete_pair(self):
        for wrong_value in (0, -1, True, None, "1", float("inf"), float("nan")):
            with self.subTest(wrong_value=wrong_value):
                source = {**self.pair, "browser_profile": {**self.profile, "screen_width": wrong_value}}
                self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, source))
                self.assertIsNone(self.recover())
                self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_only_matching_source_and_device_id_can_complete_partial_profile(self):
        self.assertTrue(device_profiles.save_profile(
            self.account_id, self.email, {"device_id": "original"}, origin="legacy_account_data",
        ))
        before = encrypted_device_payload(self.account_id)
        record_fixtures.update_account(self.account_id, {"extra_json": self.pair})
        self.assertIsNone(self.recover())
        record_fixtures.update_account(self.account_id, {**self.pair, "extra_json": {}, "device_id": "different"})
        self.assertIsNone(self.recover())
        self.assertEqual(encrypted_device_payload(self.account_id), before)
        record_fixtures.update_account(self.account_id, self.pair)
        result = self.recover()
        self.assertEqual(result["source"], "legacy_account_data")
        self.assertEqual(result["browser_profile"], self.profile)
        self.assertEqual(result, device_profiles.load_profile(self.account_id, self.email))

    def test_unreadable_or_mismatched_session_cannot_fall_back_to_legacy(self):
        record_fixtures.update_account(self.account_id, self.pair)
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.email, self.pair))
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            self.assertIsNone(self.recover())
        other = record_fixtures.create_account({"email": "other@example.test"})
        self.assertTrue(protocol_sessions.save_session(other, "other@example.test", self.pair))
        facts.copy_session_ciphertext(other, self.account_id)
        self.assertIsNone(self.recover())
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_existing_profile_is_never_replaced_under_wrong_key_or_email(self):
        self.assertTrue(device_profiles.save_profile(self.account_id, self.email, self.pair))
        before = encrypted_device_payload(self.account_id)
        record_fixtures.update_account(self.account_id, {**self.pair, "device_id": "different"})
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            self.assertIsNone(self.recover())
        self.assertIsNone(backfill_existing_profile(self.account_id, "other@example.test"))
        record_fixtures.update_account(self.account_id, {"email": "new@example.test"})
        self.assertIsNone(backfill_existing_profile(self.account_id, "new@example.test"))
        self.assertEqual(encrypted_device_payload(self.account_id), before)

    def test_numeric_account_id_alone_cannot_prove_identity_ownership(self):
        facts.insert_unbound_identity(self.account_id, self.profile)
        self.assertIsNone(self.recover())
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.email))

    def test_first_recovery_has_fixed_query_cost(self):
        orm_account_setup.initialize_device_profiles()
        orm_account_setup.initialize_protocol_sessions()
        orm_account_setup.initialize_protocol_identity()
        record_fixtures.update_account(self.account_id, self.pair)
        with query_count() as count:
            result = self.recover()
        self.assertEqual(result["source"], "legacy_account_data")
        self.assertEqual(count.count, 5)

    def test_concurrent_recovery_writes_only_once(self):
        record_fixtures.update_account(self.account_id, self.pair)
        ready = Barrier(2)

        def recover():
            ready.wait(timeout=10)
            return self.recover()

        with mapped_operations() as mapped, ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(recover) for _ in range(2)]
            first, second = [future.result(timeout=15) for future in futures]
        self.assertEqual(first["source"], "legacy_account_data")
        self.assertEqual(first, second)
        self.assertEqual(mapped["write"], ["account_device_profiles"])
