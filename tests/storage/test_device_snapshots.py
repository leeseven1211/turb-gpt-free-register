# -*- coding: utf-8 -*-
"""Account/email-bound immutable device evidence, using real isolated PostgreSQL."""
import copy
import importlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Barrier, Thread
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import postgres as pg, records
from tests.support_pg import PostgresTestCase


class DeviceSnapshotStoreTests(PostgresTestCase):
    def setUp(self):
        self.store = importlib.import_module("core.storage.accounts.device_snapshots")
        key = patch.dict(os.environ, {
            "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        })
        key.start()
        self.addCleanup(key.stop)
        records.init()
        self.email = "snapshot@example.test"
        self.account_id = records.insert_row(records.ACCOUNTS, {"email": self.email})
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
                "screen": "2560x1440", "device_memory": 8,
                "timezone_offset": -480, "empty_hint": "", "optional": None,
                "nested": [{"window_outer_width": 0, "ratio": 1.25}],
            },
            "captured_fields": ["screen", "device_memory", "timezone_offset",
                                "empty_hint", "optional", "nested"],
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

    def test_roundtrip_preserves_values_and_encrypts_device_evidence(self):
        saved = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        loaded = self.store.load_registration_snapshot(
            self.account_id, self.email, registration_driver="protocol")
        self.assertTrue(saved["created"])
        self.assertEqual(saved["id"], loaded.pop("id"))
        self.assertEqual(saved["digest"], loaded.pop("digest"))
        self.assertEqual({"account_id": self.account_id, "normalized_email": self.email},
                         loaded.pop("binding"))
        self.assertEqual(self.snapshot, loaded)
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT encrypted_payload FROM {pg.qualified('account_device_snapshots')}")
            encrypted = cur.fetchone()[0]
        self.assertNotIn("device-fixture", encrypted)
        self.assertNotIn("Actual GPU", encrypted)
        self.assertNotIn("UA-fixture", encrypted)
        self.assertNotIn("device-fixture", json.dumps(records.get_row(records.ACCOUNTS, self.account_id)))
        self.assertIsNone(self.store.load_registration_snapshot(
            self.account_id, self.email, registration_driver="rust"))

    def test_loads_expose_verified_row_digest_and_resaving_metadata_keeps_evidence_id(self):
        for kind in ("registration", "operation"):
            with self.subTest(capture_kind=kind):
                snapshot = copy.deepcopy(self.snapshot)
                snapshot.update(capture_kind=kind, operation=(
                    "registration" if kind == "registration" else "password_reset"))
                first = self.store.save_snapshot(self.account_id, self.email, snapshot)
                loader = (self.store.load_registration_snapshot if kind == "registration"
                          else self.store.load_latest_operation_snapshot)
                loaded = loader(self.account_id, self.email)
                with pg.connect() as conn, conn.cursor() as cur:
                    cur.execute(
                        f"SELECT snapshot_digest,encrypted_payload "
                        f"FROM {pg.qualified('account_device_snapshots')} WHERE id=%s",
                        (first["id"],),
                    )
                    digest, ciphertext = cur.fetchone()
                self.assertEqual(digest, loaded["digest"])
                self.assertEqual(first["digest"], loaded["digest"])
                self.assertEqual(64, len(loaded["digest"]))
                # Read metadata is outside the original envelope and digest.
                repeated = self.store.save_snapshot(self.account_id, self.email, {
                    **loaded, "id": -1, "digest": "untrusted-read-metadata",
                    "binding": {"account_id": -1, "normalized_email": "untrusted"},
                })
                self.assertFalse(repeated["created"])
                self.assertEqual(first["id"], repeated["id"])
                self.assertEqual(digest, repeated["digest"])
                with pg.connect() as conn, conn.cursor() as cur:
                    cur.execute(
                        f"SELECT snapshot_digest,encrypted_payload "
                        f"FROM {pg.qualified('account_device_snapshots')} WHERE id=%s",
                        (first["id"],),
                    )
                    self.assertEqual((digest, ciphertext), cur.fetchone())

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
        operation.update(capture_kind="operation", operation="password_reset",
                         profile_source="operation_runtime", profile_driver="rust",
                         captured_at="2026-11-28T03:00:00+00:00")
        first = self.store.save_snapshot(self.account_id, self.email, operation)
        repeated = self.store.save_snapshot(self.account_id, self.email, operation)
        self.assertEqual(first["id"], repeated["id"])
        self.assertFalse(repeated["created"])
        operation.update(profile_driver="protocol", captured_at="2026-11-28T04:00:00+00:00")
        second = self.store.save_snapshot(self.account_id, self.email, operation)
        self.assertNotEqual(first["id"], second["id"])
        self.assertEqual(second["id"], self.store.load_latest_operation_snapshot(
            self.account_id, self.email)["id"])
        rust = self.store.load_latest_operation_snapshot(
            self.account_id, self.email, profile_driver="rust")
        self.assertEqual(first["id"], rust["id"])
        self.assertEqual("protocol", rust["registration_driver"])
        self.assertEqual("rust", rust["profile_driver"])
        self.assertIsNone(self.store.load_latest_operation_snapshot(
            self.account_id, self.email, profile_driver="roxy"))
        self.assertEqual(3, len(self.store.list_snapshot_metadata(self.account_id, self.email)))

    def test_email_change_blocks_reads_and_mismatched_writes(self):
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        with self.assertRaisesRegex(ValueError, "account_email_mismatch"):
            self.store.save_snapshot(self.account_id, "other@example.test", self.snapshot)
        records.patch_row(records.ACCOUNTS, self.account_id, {"email": "renamed@example.test"})
        for address in (self.email, "renamed@example.test"):
            self.assertIsNone(self.store.load_registration_snapshot(self.account_id, address))
            self.assertEqual([], self.store.list_snapshot_metadata(self.account_id, address))

    def test_nested_credentials_and_non_device_http_headers_are_removed(self):
        self.snapshot["raw_payload"]["nested"] = [{
            "access_token": "secret-at", "cookies": [{"value": "secret-cookie"}],
            "otp": "secret-otp", "react_props": {"value": "secret-react"},
            "__reactProps$fixture": "secret-react-props",
            "token_count": 16, "window_outer_width": 0,
        }]
        self.snapshot["vm_observation"]["navigator"] = {
            "platform": "Win32", "refresh_token": "secret-refresh",
        }
        self.snapshot["http_observation"]["headers"].update({
            "Authorization": "Bearer secret-auth", "Cookie": "secret-cookie",
            "Set-Cookie": "secret-set-cookie", "X-Debug": "secret-debug",
            "Accept-Language": {"status": "sent_value", "value": "en-US,en;q=0.9"},
        })
        original = copy.deepcopy(self.snapshot)
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        loaded = self.store.load_registration_snapshot(self.account_id, self.email)
        self.assertEqual([{"token_count": 16, "window_outer_width": 0}],
                         loaded["raw_payload"]["nested"])
        self.assertEqual({"platform": "Win32"}, loaded["vm_observation"]["navigator"])
        self.assertEqual({"status": "sent_empty", "value": ""},
                         loaded["http_observation"]["headers"]["Sec-CH-UA-Model"])
        self.assertEqual({"status": "not_sent"},
                         loaded["http_observation"]["headers"]["Sec-CH-UA-Arch"])
        self.assertEqual({"status": "unobserved"},
                         loaded["http_observation"]["headers"]["Sec-CH-UA-Bitness"])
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

    def test_transport_scope_and_safe_diagnostics_survive_without_private_urls(self):
        self.snapshot["http_observation"] = {
            "status": "partial", "scope": "transport_dispatch_explicit_headers",
            "observation_scope": "execute_boundary_effective_device_headers",
            "wire_verified": False,
            "native_defaults_not_observed": True,
            "requests": [{
                "host": "auth.openai.com", "method": "POST",
                "request_category": "password_verify", "emulation": "chrome146",
                "headers": {"user-agent": {"state": "sent_value", "value": "Actual UA"}},
                "url": "https://auth.openai.com/?secret=query",
            }],
            "diagnostics": [{"code": "capture_failed", "error_type": "ValueError",
                             "message": "secret-error-message"}],
        }
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        http = self.store.load_registration_snapshot(self.account_id, self.email)["http_observation"]
        self.assertTrue(http["native_defaults_not_observed"])
        self.assertEqual("execute_boundary_effective_device_headers", http["observation_scope"])
        self.assertIs(http["wire_verified"], False)
        self.assertEqual("auth.openai.com", http["requests"][0]["host"])
        self.assertEqual("POST", http["requests"][0]["method"])
        self.assertEqual("chrome146", http["requests"][0]["emulation"])
        self.assertEqual([{"code": "capture_failed", "error_type": "ValueError"}],
                         http["diagnostics"])
        self.assertNotIn("secret", json.dumps(http))

    def test_explicit_provenance_is_preserved_and_participates_in_idempotency(self):
        self.snapshot.update(capture_kind="operation", operation="legacy_import", captured_at=None)
        self.snapshot["provenance"] = {
            "source_updated_at": "2026-11-20T00:00:00+00:00",
            "field_sources": {"raw_payload": "legacy_device_payload.browser_profile"},
        }
        first = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        self.assertFalse(self.store.save_snapshot(self.account_id, self.email, self.snapshot)["created"])
        loaded = self.store.load_latest_operation_snapshot(self.account_id, self.email)
        self.assertEqual(self.snapshot["provenance"], loaded["provenance"])
        self.snapshot["provenance"]["source_updated_at"] = "2026-11-21T00:00:00+00:00"
        self.assertNotEqual(first["id"], self.store.save_snapshot(
            self.account_id, self.email, self.snapshot)["id"])

    def test_later_legacy_import_does_not_replace_latest_actual_operation(self):
        self.snapshot.update(capture_kind="operation", operation="password_reset")
        actual = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        legacy = copy.deepcopy(self.snapshot)
        legacy.update(operation="legacy_import", captured_at=None,
                      profile_source="legacy_account_device_profiles",
                      kernel_build=None, generator_version=None)
        imported = self.store.save_snapshot(self.account_id, self.email, legacy)
        self.assertGreater(imported["id"], actual["id"])
        self.assertEqual(actual["id"], self.store.load_latest_operation_snapshot(
            self.account_id, self.email)["id"])
        self.assertEqual(2, len(self.store.list_snapshot_metadata(self.account_id, self.email)))

    def test_built_native_probe_crosses_real_bridge_and_encrypted_postgres_without_projection(self):
        binary = os.getenv("SENTINEL_TEST_NATIVE_BINARY")
        if not binary:
            self.skipTest("explicit freshly built SENTINEL_TEST_NATIVE_BINARY required")
        self.assertTrue(Path(binary).is_file(), "configured native acceptance binary is missing")
        from core.kernels.rust.sentinel_rs.device_bridge import read_device_snapshot

        class Collector(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b"{}")

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), Collector)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as directory:
                path = Path(directory)
                env = dict(os.environ, SENTINEL_PROTOCOL="1",
                           SENTINEL_DEVICE_SNAPSHOT_PATH=str(path / "device_snapshot.json"))
                start = {"v": 1, "type": "start", "data": {
                    "email": self.email, "device_id": "native-probe-device",
                    "device_probe_url": f"http://127.0.0.1:{server.server_port}/",
                }}
                completed = subprocess.run(
                    [binary, "device-probe", "--protocol"], input=json.dumps(start) + "\n",
                    text=True, capture_output=True, timeout=30, env=env,
                )
                self.assertEqual(0, completed.returncode, "native device-probe process failed")
                emitted = [json.loads(line) for line in completed.stdout.splitlines()
                           if line.startswith("{")]
                results = [event["data"] for event in emitted if event.get("type") == "result"]
                self.assertEqual(1, len(results))
                actual = results[0]
                bridged = read_device_snapshot(path)
                self.assertIsNotNone(bridged, "real bridge rejected native probe sidecar")
                self.assertEqual(actual, bridged)
                self.assertIsInstance(actual["captured_at"], str)
                self.assertGreater(len(actual["raw_payload"]), 30)
                self.assertTrue(actual["kernel_build"]["fingerprint"])
                self.assertTrue(actual["vm_observation"]["observation_scope"])
                http = actual["http_observation"]
                self.assertEqual("execute_boundary_effective_device_headers", http["observation_scope"])
                self.assertIs(http["wire_verified"], False)
                self.assertGreater(len(http["requests"]), 0)
                saved = self.store.save_snapshot(self.account_id, self.email, bridged)
                loaded = self.store.load_latest_operation_snapshot(self.account_id, self.email)
                self.assertEqual(saved["id"], loaded["id"])
                for field in ("raw_payload", "vm_observation", "kernel_build",
                              "http_observation", "captured_at", "device_id", "emulation"):
                    self.assertEqual(actual[field], loaded[field], field)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_partial_unknowns_remain_unknown_and_metadata_contains_no_device_values(self):
        self.snapshot.update(registration_driver=None, kernel_build=None,
                             generator_version=None, emulation=None)
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        metadata = self.store.list_snapshot_metadata(self.account_id, self.email)[0]
        self.assertEqual("partial", metadata["observation_status"])
        self.assertIsNone(metadata["registration_driver"])
        self.assertIsNone(metadata["kernel_build"])
        self.assertIn("kernel_build", metadata["missing_fields"])
        self.assertIn("generator_version", metadata["missing_fields"])
        for field in ("raw_payload", "http_observation", "vm_observation", "device_id"):
            self.assertNotIn(field, metadata)
        self.assertNotIn("Actual GPU", json.dumps(metadata))
        self.assertNotIn("UA-fixture", json.dumps(metadata))
        self.assertEqual(64, len(metadata["device_id_sha256"]))

    def test_caller_first_write_initializes_in_the_same_transaction(self):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TABLE IF EXISTS {pg.qualified('account_device_snapshots')}")
        class AbortTransaction(Exception):
            pass
        with patch.object(self.store, "_READY_KEY", None):
            with self.assertRaises(AbortTransaction):
                with pg.connect() as conn, conn.cursor() as cur:
                    cur.execute(
                        f"INSERT INTO {pg.qualified('registered_accounts')} "
                        "(email, created_at, updated_at) VALUES (%s, now(), now()) RETURNING id",
                        ("uncommitted@example.test",),
                    )
                    account_id = cur.fetchone()[0]
                    self.store.save_snapshot(
                        account_id, "uncommitted@example.test", self.snapshot, conn=conn)
                    raise AbortTransaction()
            with pg.connect() as conn, conn.cursor() as cur:
                cur.execute("SELECT to_regclass(%s)", (pg.qualified('account_device_snapshots'),))
                self.assertIsNone(cur.fetchone()[0])
                cur.execute(
                    f"SELECT count(*) FROM {pg.qualified('registered_accounts')} WHERE email=%s",
                    ("uncommitted@example.test",),
                )
                self.assertEqual(0, cur.fetchone()[0])
            self.store.init()

    def test_caller_transaction_rollback_undoes_snapshot_without_implicit_commit(self):
        self.store.init()
        class AbortTransaction(Exception):
            pass
        with self.assertRaises(AbortTransaction):
            with pg.connect() as conn:
                self.store.save_snapshot(self.account_id, self.email, self.snapshot, conn=conn)
                raise AbortTransaction()
        self.assertIsNone(self.store.load_registration_snapshot(self.account_id, self.email))

    def test_ciphertext_swapping_between_rows_or_accounts_is_rejected(self):
        first = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        operation = copy.deepcopy(self.snapshot)
        operation.update(capture_kind="operation", operation="refresh_at")
        second = self.store.save_snapshot(self.account_id, self.email, operation)
        other = records.insert_row(records.ACCOUNTS, {"email": "other@example.test"})
        third = self.store.save_snapshot(other, "other@example.test", self.snapshot)
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {pg.qualified('account_device_snapshots')} SET encrypted_payload="
                f"(SELECT encrypted_payload FROM {pg.qualified('account_device_snapshots')} WHERE id=%s)"
                " WHERE id IN (%s,%s)", (first["id"], second["id"], third["id"]),
            )
        self.assertIsNone(self.store.load_latest_operation_snapshot(self.account_id, self.email))
        self.assertIsNone(self.store.load_registration_snapshot(other, "other@example.test"))

    def test_parallel_registration_writes_keep_exactly_one_immutable_snapshot(self):
        self.store.init()
        barrier = Barrier(2)
        def save(screen):
            snapshot = copy.deepcopy(self.snapshot)
            snapshot["raw_payload"]["screen"] = screen
            barrier.wait(timeout=5)
            try:
                return self.store.save_snapshot(self.account_id, self.email, snapshot)["created"]
            except self.store.DeviceSnapshotConflict:
                return "conflict"
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(save, ("2560x1440", "1920x1080")))
        self.assertCountEqual([True, "conflict"], results)
        self.assertEqual(1, len(self.store.list_snapshot_metadata(self.account_id, self.email)))
