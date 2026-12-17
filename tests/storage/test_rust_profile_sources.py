"""普通 Rust 刷新只读取当前身份的实际原生来源，使用隔离 PostgreSQL。"""
import os
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage.accounts import device_snapshots as store
from tests.storage_support import rust_profile_sources as facts
from tests.support_pg import PostgresTestCase


class RustProfileSourceTests(PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        self.email = "rust-source@example.test"
        self.account_id = facts.prepare_account(self.email)

    def snapshot(self, device_id="original-device", **changes):
        payload = {
            "capture_kind": "operation", "operation": "refresh_at",
            "registration_driver": "protocol", "profile_driver": "sentinel_rs",
            "profile_source": "runtime", "kernel_build": {"revision": "fixture"},
            "generator_version": "sentinel-rs/device-fingerprint-v1/vm-observation-v2",
            "device_id": device_id, "emulation": "chrome146",
            "raw_payload": {"user_agent": "native-UA", "screen_width": 1920,
                            "country_code": "", "ua_model": '""', "is_mobile": False,
                            "device_pixel_ratio": 1.25},
            "captured_fields": ["user_agent", "screen_width"],
            "http_observation": {"headers": {"user-agent": "native-UA"}},
            "vm_observation": {"observed": True},
            "captured_at": "2026-12-01T00:00:00+00:00", "observation_status": "partial",
        }
        payload.update(changes)
        return payload

    def save(self, **changes):
        return facts.save(self.account_id, self.email, self.snapshot(**changes))

    def sources(self, **kwargs):
        return store.list_rust_profile_sources(self.account_id, self.email, "original-device", **kwargs)

    def test_recovers_original_after_more_than_default_limit_drifted_snapshots(self):
        original = self.save()
        for index in range(20):
            self.save(device_id=f"drifted-{index}")
        rows = self.sources()
        self.assertEqual([original["id"]], [row["id"] for row in rows])

    def test_returns_finite_native_fields_without_observations_or_unknown_extensions(self):
        raw = self.snapshot()["raw_payload"]
        raw.update(extension={"screen": 123}, authorization="private", fingerprint_id="fp-original")
        saved = self.save(raw_payload=raw)
        row = self.sources()[0]
        self.assertEqual({
            "id", "digest", "device_id", "capture_kind", "operation", "profile_driver",
            "profile_source", "captured_at", "generator_version", "emulation", "raw_payload",
        }, set(row))
        self.assertEqual(saved["digest"], row["digest"])
        self.assertEqual({name: value for name, value in raw.items()
                          if name not in {"extension", "authorization"}}, row["raw_payload"])
        self.assertEqual("", row["raw_payload"]["country_code"])
        self.assertEqual('""', row["raw_payload"]["ua_model"])

    def test_filters_driver_runtime_capture_and_legacy_provenance(self):
        self.save(profile_driver="protocol")
        self.save(profile_source="legacy_account_device_profiles")
        self.save(operation="legacy_import")
        self.save(device_id="different-device")
        expected = self.save(operation="password_reset")
        self.assertEqual([expected["id"]], [row["id"] for row in self.sources()])

    def test_bound_identity_rejects_other_accounts_old_email_and_ciphertext_swap(self):
        first = self.save()
        other_email = "other-rust-source@example.test"
        other_account = facts.prepare_account(other_email)
        other = facts.save(other_account, other_email, self.snapshot())
        facts.swap_ciphertext(other["id"], first["id"])
        self.assertEqual([], self.sources())
        self.assertEqual([], store.list_rust_profile_sources(
            self.account_id, other_email, "original-device"))
        facts.change_email(other_account, "rebound@example.test")
        self.assertEqual([], store.list_rust_profile_sources(other_account, other_email, "original-device"))

    def test_registration_is_always_read_independently_of_operation_scan(self):
        registered = self.save(capture_kind="registration", operation="registration")
        for index in range(129):
            self.save(device_id=f"drifted-{index}")
        self.assertEqual([registered["id"]], [row["id"] for row in self.sources(limit=1)])

    def test_scan_overflow_is_explicit_instead_of_false_absence(self):
        self.save()
        for index in range(129):
            self.save(device_id=f"drifted-{index}")
        with self.assertRaisesRegex(store.DeviceSnapshotError, "rust_profile_sources_scan_limit"):
            self.sources()

    def test_limit_is_clamped_to_32_and_newest_matches_are_first(self):
        saved = [self.save(operation=f"refresh_fixture_{index}") for index in range(40)]
        rows = self.sources(limit=999)
        self.assertEqual([row["id"] for row in reversed(saved[-32:])], [row["id"] for row in rows])
        self.assertEqual(8, len(self.sources()))

    def test_cold_read_leaves_missing_table_absent_without_initialization(self):
        facts.remove_snapshot_table()
        with patch.object(store, "init", side_effect=AssertionError("读取不得初始化")):
            self.assertEqual([], self.sources())
        self.assertFalse(facts.snapshot_table_exists())

    def test_invalid_identity_never_opens_database(self):
        with patch.object(store.postgres_store, "connect", side_effect=AssertionError("无效输入不得读库")):
            for account_id, email, device_id in (
                (True, self.email, "did"), (0, self.email, "did"),
                (self.account_id, "", "did"), (self.account_id, self.email, ""),
            ):
                self.assertEqual([], store.list_rust_profile_sources(account_id, email, device_id))
