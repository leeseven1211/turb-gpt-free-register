"""DeviceSnapshotStoreTests 的分组测试；原测试类保留收集身份和生命周期。"""

import copy
import json
from tests.storage_support import record_fixtures
from tests.storage_support import device_snapshots_scenario
from tests.storage_support import device_snapshots_database_facts1
from tests.storage_support import device_snapshots_transaction_facts1


class DeviceSnapshotStoreTestsCases1:
    def test_roundtrip_preserves_values_and_encrypts_device_evidence(self):
        saved = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        loaded = self.store.load_registration_snapshot(self.account_id, self.email, registration_driver="protocol")
        self.assertTrue(saved["created"])
        self.assertEqual(saved["id"], loaded.pop("id"))
        self.assertEqual(saved["digest"], loaded.pop("digest"))
        self.assertEqual({"account_id": self.account_id, "normalized_email": self.email}, loaded.pop("binding"))
        self.assertEqual(self.snapshot, loaded)
        encrypted = device_snapshots_scenario.roundtrip_preserves_values_and_encrypts_device_evidence_database_8()
        self.assertNotIn("device-fixture", encrypted)
        self.assertNotIn("Actual GPU", encrypted)
        self.assertNotIn("UA-fixture", encrypted)
        self.assertNotIn("device-fixture", json.dumps(record_fixtures.snapshot_account(self.account_id)))
        self.assertIsNone(
            self.store.load_registration_snapshot(self.account_id, self.email, registration_driver="rust")
        )

    def test_loads_expose_verified_row_digest_and_resaving_metadata_keeps_evidence_id(self):
        for kind in ("registration", "operation"):
            with self.subTest(capture_kind=kind):
                snapshot = copy.deepcopy(self.snapshot)
                snapshot.update(
                    capture_kind=kind, operation=("registration" if kind == "registration" else "password_reset")
                )
                first = self.store.save_snapshot(self.account_id, self.email, snapshot)
                loader = (
                    self.store.load_registration_snapshot
                    if kind == "registration"
                    else self.store.load_latest_operation_snapshot
                )
                loaded = loader(self.account_id, self.email)
                ciphertext, digest = (
                    device_snapshots_transaction_facts1.loads_expose_verified_row_digest_and_resaving_metadata_keeps_evidence_id_facts_1(
                        first
                    )
                )
                self.assertEqual(digest, loaded["digest"])
                self.assertEqual(first["digest"], loaded["digest"])
                self.assertEqual(64, len(loaded["digest"]))
                # Read metadata is outside the original envelope and digest.
                repeated = self.store.save_snapshot(
                    self.account_id,
                    self.email,
                    {
                        **loaded,
                        "id": -1,
                        "digest": "untrusted-read-metadata",
                        "binding": {"account_id": -1, "normalized_email": "untrusted"},
                    },
                )
                self.assertFalse(repeated["created"])
                self.assertEqual(first["id"], repeated["id"])
                self.assertEqual(digest, repeated["digest"])
                observed_1 = device_snapshots_database_facts1.loads_expose_verified_row_digest_and_resaving_metadata_keeps_evidence_id_facts_1(
                    first
                )
                self.assertEqual((digest, ciphertext), observed_1)

    def test_registration_retry_is_idempotent_but_different_evidence_conflicts(self):
        first = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        reordered = dict(reversed(list(self.snapshot.items())))
        reordered["raw_payload"] = dict(reversed(list(self.snapshot["raw_payload"].items())))
        repeated = self.store.save_snapshot(self.account_id, self.email, reordered)
        self.assertEqual(first["id"], repeated["id"])
        self.assertFalse(repeated["created"])
        changed = copy.deepcopy(self.snapshot)
        changed["raw_payload"]["screen"] = "1920x1080"
        with self.assertRaisesRegex(self.store.DeviceSnapshotConflict, "registration_conflict"):
            self.store.save_snapshot(self.account_id, self.email, changed)
        loaded = self.store.load_registration_snapshot(self.account_id, self.email)
        self.assertEqual("2560x1440", loaded["raw_payload"]["screen"])
        self.assertEqual(1, len(self.store.list_snapshot_metadata(self.account_id, self.email)))

    def test_operations_append_and_driver_filter_keeps_actual_provenance(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        operation = copy.deepcopy(self.snapshot)
        operation.update(
            capture_kind="operation",
            operation="password_reset",
            profile_source="operation_runtime",
            profile_driver="rust",
            captured_at="2026-11-28T03:00:00+00:00",
        )
        first = self.store.save_snapshot(self.account_id, self.email, operation)
        repeated = self.store.save_snapshot(self.account_id, self.email, operation)
        self.assertEqual(first["id"], repeated["id"])
        self.assertFalse(repeated["created"])
        operation.update(profile_driver="protocol", captured_at="2026-11-28T04:00:00+00:00")
        second = self.store.save_snapshot(self.account_id, self.email, operation)
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(second["id"], self.store.load_latest_operation_snapshot(self.account_id, self.email)["id"])
        rust = self.store.load_latest_operation_snapshot(self.account_id, self.email, profile_driver="rust")
        self.assertEqual(first["id"], rust["id"])
        self.assertEqual("protocol", rust["registration_driver"])
        self.assertEqual("rust", rust["profile_driver"])
        self.assertIsNone(self.store.load_latest_operation_snapshot(self.account_id, self.email, profile_driver="roxy"))
        self.assertEqual(3, len(self.store.list_snapshot_metadata(self.account_id, self.email)))

    def test_email_change_blocks_reads_and_mismatched_writes(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        with self.assertRaisesRegex(ValueError, "account_email_mismatch"):
            self.store.save_snapshot(self.account_id, "other@example.test", self.snapshot)
        record_fixtures.update_account(self.account_id, {"email": "renamed@example.test"})
        for address in (self.email, "renamed@example.test"):
            self.assertIsNone(self.store.load_registration_snapshot(self.account_id, address))
            self.assertEqual([], self.store.list_snapshot_metadata(self.account_id, address))

    def test_nested_credentials_and_non_device_http_headers_are_removed(self):
        self.snapshot["raw_payload"]["nested"] = [
            {
                "access_token": "secret-at",
                "cookies": [{"value": "secret-cookie"}],
                "otp": "secret-otp",
                "react_props": {"value": "secret-react"},
                "__reactProps$fixture": "secret-react-props",
                "token_count": 16,
                "window_outer_width": 0,
            }
        ]
        self.snapshot["vm_observation"]["navigator"] = {
            "platform": "Win32",
            "refresh_token": "secret-refresh",
        }
        self.snapshot["http_observation"]["headers"].update(
            {
                "Authorization": "Bearer secret-auth",
                "Cookie": "secret-cookie",
                "Set-Cookie": "secret-set-cookie",
                "X-Debug": "secret-debug",
                "Accept-Language": {"status": "sent_value", "value": "en-US,en;q=0.9"},
            }
        )
        original = copy.deepcopy(self.snapshot)
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        loaded = self.store.load_registration_snapshot(self.account_id, self.email)
        self.assertEqual([{"token_count": 16, "window_outer_width": 0}], loaded["raw_payload"]["nested"])
        self.assertEqual({"platform": "Win32"}, loaded["vm_observation"]["navigator"])
        self.assertEqual(
            {"status": "sent_empty", "value": ""}, loaded["http_observation"]["headers"]["Sec-CH-UA-Model"]
        )
        self.assertEqual({"status": "not_sent"}, loaded["http_observation"]["headers"]["Sec-CH-UA-Arch"])
        self.assertEqual({"status": "unobserved"}, loaded["http_observation"]["headers"]["Sec-CH-UA-Bitness"])
        self.assertNotIn("secret-", json.dumps(loaded))
        self.assertEqual(original, self.snapshot)

    def test_missing_source_or_device_payload_is_rejected_explicitly(self):
        for field in ("profile_driver", "profile_source", "raw_payload"):
            with self.subTest(field=field):
                snapshot = copy.deepcopy(self.snapshot)
                snapshot.pop(field)
                with self.assertRaisesRegex(ValueError, "missing_" + field):
                    self.store.save_snapshot(self.account_id, self.email, snapshot)
        secret_only = copy.deepcopy(self.snapshot)
        secret_only["raw_payload"] = {"access_token": "secret-at"}
        with self.assertRaisesRegex(ValueError, "missing_raw_payload"):
            self.store.save_snapshot(self.account_id, self.email, secret_only)
