"""设备档案的冷启动、历史信封、冲突和并发保护。"""
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import accounts
from core.storage.accounts import device_profiles as store
from core.storage.accounts.device_profile_backfill import backfill_existing_profile
from tests.storage_support import device_profiles as facts
from tests.storage_support import record_fixtures as records
from tests.storage_support.orm_rows import query_count
from tests.support_pg import PostgresTestCase


class InitializedProfileReadTests(PostgresTestCase):
    def test_missing_initialized_table_is_not_a_cold_read(self):
        email = "schema-failure@example.test"
        account_id = records.create_account({"email": email})
        self.assertFalse(store.touch_last_used(account_id, email))
        self.assertTrue(facts.has_profile_table())
        facts.hide_initialized_profile_table()
        with self.assertRaises(Exception) as failure:
            store.load_profile(account_id, email)
        self.assertEqual(getattr(failure.exception, "sqlstate", None), "42P01")
        self.assertFalse(facts.has_profile_table())


class ColdProfileReadTests(PostgresTestCase):
    def test_missing_table_does_not_initialize_or_leave_an_aborted_transaction(self):
        email = "cold@example.test"
        account_id = records.create_account({"email": email})
        self.assertFalse(facts.has_profile_table())
        with query_count() as count:
            self.assertIsNone(store.load_profile(account_id, email))
        self.assertEqual(count.count, 1)
        self.assertFalse(facts.has_profile_table())
        self.assertEqual(records.snapshot_account(account_id)["email"], email)


class ProfileProtectionTests(PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        self.email = "synthetic@example.test"
        self.account_id = records.create_account({"email": self.email})
        self.args = (self.account_id, self.email)
        self.fields = dict(screen_width=2, screen_height=3, hardware_concurrency=4, device_memory=5,
                           device_pixel_ratio=1, js_heap_size_limit=6)
        self.main = {"device_id": "primary", "browser_profile": self.fields}
        self.slot = {**self.main, "device_id": "secondary"}
        self.start = datetime(2024, 1, 1, tzinfo=timezone.utc)

    def save(self, payload=None, **kwargs):
        kwargs.setdefault("origin", "registration_native")
        return store.save_profile(*self.args, self.main if payload is None else payload, **kwargs)

    def state(self):
        return facts.profile_state(self.account_id)

    def install_old(self):
        self.assertTrue(self.save(now=self.start))
        old = facts.envelope_for(self.account_id)
        old["provenance"] = {"revision": "v0"}
        old["extra"] = {"test": ["retained"]}
        old["payload"].pop("profile_tier")
        old["payload"]["extensions"] = ["private"]
        old["payload"]["browser_profile"]["cookies"] = "private"
        old["payload"]["secondary_profiles"] = {"future": {"extra": "private"}}
        facts.replace_envelope(self.account_id, old)
        return old

    def test_protected_conflicts_never_touch_or_rewrite_either_slot(self):
        self.install_old()
        self.assertTrue(store.save_secondary_profile(*self.args, "rust", self.slot))
        before = self.state()
        for options in ({}, {"overwrite": True}, {"overwrite": False}):
            self.assertFalse(self.save(self.slot, **options))
        self.assertFalse(self.save(overwrite=False))
        self.assertFalse(self.save(origin="registration_login"))
        self.assertFalse(self.save({**self.main, "browser_profile": {**self.fields, "device_pixel_ratio": True}}))
        self.assertFalse(store.remember_session(*self.args, self.slot, origin="registration_native"))
        self.assertFalse(store.save_secondary_profile(*self.args, "rust", self.main))
        self.assertFalse(store.save_secondary_profile(*self.args, "unknown", self.main))
        self.assertTrue(store.save_secondary_profile(*self.args, "rust", self.slot))
        self.assertEqual(before, self.state())

    def test_legacy_metadata_survives_touch_secondary_and_rebind(self):
        old = self.install_old()
        before = self.state()
        with query_count() as count:
            self.assertTrue(store.touch_last_used(*self.args))
        self.assertEqual(count.count, 3)
        self.assertGreater(self.state()["used"], before["used"])
        self.assertEqual(before["cipher"], self.state()["cipher"])
        used = self.state()["used"]
        with query_count() as count:
            self.assertTrue(store.save_secondary_profile(*self.args, "rust", self.slot))
        self.assertEqual(count.count, 3)
        destination = "next@example.test"
        self.assertTrue(accounts.finish_account_email_change(self.account_id, ok=True, new_email=destination))
        self.assertEqual(self.state()["used"], used)
        after = facts.envelope_for(self.account_id)
        for key in ("provenance", "extra"):
            self.assertEqual(after[key], old[key])
        self.assertEqual(after["payload"]["extensions"], ["private"])
        self.assertEqual(after["payload"]["secondary_profiles"]["future"], {"extra": "private"})
        current = store.load_profile(self.account_id, destination)
        self.assertEqual(current["profile_tier"], "birth")
        self.assertEqual(current["secondary_profiles"]["rust"]["device_id"], "secondary")
        self.assertNotIn("private", str(current))
        self.assertNotIn("private", str(backfill_existing_profile(self.account_id, destination)))

    def test_only_complete_same_origin_can_fill_and_keep_nested_metadata(self):
        self.assertTrue(self.save({"device_id": "primary"}))
        old = facts.envelope_for(self.account_id)
        old["payload"]["browser_profile"] = {"viewport": {"width": 2, "audit": "private"}}
        facts.replace_envelope(self.account_id, old)
        before = self.state()
        pair = {**self.main, "browser_profile": {**self.fields, "viewport": {"width": 2}}}
        self.assertFalse(store.touch_last_used(*self.args))
        self.assertFalse(self.save(pair, overwrite=False))
        self.assertFalse(self.save(pair, origin="registration_roxy"))
        self.assertFalse(self.save(self.slot))
        self.assertFalse(self.save(self.main))
        self.assertEqual(before, self.state())
        self.assertTrue(self.save(pair))
        raw = facts.envelope_for(self.account_id)
        self.assertEqual(raw["payload"]["browser_profile"]["viewport"]["audit"], "private")
        self.assertNotIn("private", str(store.load_profile(*self.args)))

    def test_same_value_advances_only_last_use_and_never_moves_backwards(self):
        self.assertTrue(self.save(now=self.start))
        before = self.state()
        later = self.start + timedelta(days=1)
        self.assertTrue(self.save(now=later, overwrite=True))
        self.assertTrue(self.save(now=self.start))
        self.assertEqual({**before, "used": later}, self.state())

    def assert_preserved(self):
        before = self.state()
        self.assertIsNone(store.load_profile(*self.args))
        for options in ({}, {"overwrite": True}, {"overwrite": False}):
            self.assertFalse(self.save(**options))
        self.assertFalse(store.remember_session(*self.args, self.main))
        self.assertFalse(store.touch_last_used(*self.args))
        self.assertFalse(store.save_secondary_profile(*self.args, "rust", self.slot))
        self.assertIsNone(backfill_existing_profile(*self.args))
        with self.assertRaises(RuntimeError):
            accounts.finish_account_email_change(self.account_id, ok=True, new_email="other@example.test")
        self.assertEqual(before, self.state())
        self.assertEqual(records.snapshot_account(self.account_id)["email"], self.email)

    def test_bad_keys_and_invalid_envelopes_do_not_authorize_replacement(self):
        old = self.install_old()
        for key in ("", "bad-key", Fernet.generate_key().decode()):
            with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": key}):
                self.assert_preserved()
        self.assertEqual(facts.envelope_for(self.account_id), old)
        for value in ("{broken", {**old, "version": True}, {**old, "account_id": True},
                      {**old, "email": "other@example.test"}, {**old, "payload": []}):
            facts.replace_envelope(self.account_id, value)
            self.assert_preserved()
        facts.replace_envelope(self.account_id, "unreadable", encrypt=False)
        self.assert_preserved()

    def test_racing_touch_and_secondary_do_not_lose_metadata(self):
        old = self.install_old()
        barrier = Barrier(2)

        def write(touch):
            barrier.wait(timeout=12)
            if touch:
                return store.touch_last_used(*self.args)
            return store.save_secondary_profile(*self.args, "rust", self.slot)

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(list(pool.map(write, (True, False))), [True, True])
        self.assertGreater(self.state()["used"], self.start)
        after = facts.envelope_for(self.account_id)
        self.assertEqual(after["provenance"], old["provenance"])
        self.assertEqual(after["payload"]["secondary_profiles"]["rust"]["device_id"], "secondary")

    def test_legacy_source_inference_is_exact_and_read_only(self):
        for origin, expected in (("registration_resume", "operational"), ("registration_extra", "operational"),
                                 ("registration_protocol", "birth"), ("registration_roxy", "birth"),
                                 ("session_backfill", "backfilled"), ("protocol_identity_derived", "derived")):
            email = origin + "@example.test"
            aid = records.create_account({"email": email})
            self.assertTrue(store.save_profile(aid, email, self.main, origin=origin))
            data = facts.envelope_for(aid)
            data["payload"].pop("profile_tier")
            facts.replace_envelope(aid, data)
            before = facts.profile_state(aid)
            self.assertEqual(store.load_profile(aid, email)["profile_tier"], expected)
            self.assertEqual(facts.profile_state(aid), before)

    def test_reencryption_error_rolls_back_both_slots_and_account(self):
        from core.storage.runtime_config import RuntimeConfigStoreError

        self.install_old()
        before = self.state()
        with patch("core.storage.runtime_config.encrypt_private_text",
                   side_effect=RuntimeConfigStoreError("encryption_failed")):
            self.assertFalse(store.save_secondary_profile(*self.args, "rust", self.slot))
            with self.assertRaisesRegex(RuntimeError, "encryption_failed"):
                accounts.finish_account_email_change(self.account_id, ok=True, new_email="next@example.test")
        self.assertEqual(before, self.state())
        self.assertEqual(records.snapshot_account(self.account_id)["email"], self.email)

    def test_concurrent_change_and_first_insert_do_not_claim_a_foreign_binding(self):
        barrier = Barrier(2)
        destination = "next@example.test"

        def change():
            barrier.wait(timeout=15)
            return accounts.finish_account_email_change(self.account_id, ok=True, new_email=destination)

        def insert():
            barrier.wait(timeout=15)
            return self.save(overwrite=False)

        with ThreadPoolExecutor(2) as pool:
            first, second = pool.submit(change), pool.submit(insert)
            self.assertTrue(first.result(timeout=30))
            inserted = second.result(timeout=30)
        self.assertIsNone(store.load_profile(*self.args))
        result = store.load_profile(self.account_id, destination)
        if inserted:
            self.assertEqual(result["device_id"], "primary")
        else:
            self.assertIsNone(result)
        self.assertFalse(self.save(overwrite=False))
