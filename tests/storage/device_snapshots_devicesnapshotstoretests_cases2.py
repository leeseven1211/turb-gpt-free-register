"""DeviceSnapshotStoreTests 的分组测试；原测试类保留收集身份和生命周期。"""

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch
from tests.storage_support import device_snapshots_database_facts1
from tests.storage_support import device_snapshots_transaction_facts1
from tests.storage_support import device_snapshots_devicesnapshotstoretests_cases2_transaction_facts1


class DeviceSnapshotStoreTestsCases2:
    def test_transport_scope_and_safe_diagnostics_survive_without_private_urls(self):
        self.snapshot["http_observation"] = {
            "status": "partial",
            "scope": "transport_dispatch_explicit_headers",
            "observation_scope": "execute_boundary_effective_device_headers",
            "wire_verified": False,
            "native_defaults_not_observed": True,
            "requests": [
                {
                    "host": "auth.openai.com",
                    "method": "POST",
                    "request_category": "password_verify",
                    "emulation": "chrome146",
                    "headers": {"user-agent": {"state": "sent_value", "value": "Actual UA"}},
                    "url": "https://auth.openai.com/?secret=query",
                }
            ],
            "diagnostics": [{"code": "capture_failed", "error_type": "ValueError", "message": "secret-error-message"}],
        }
        self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        http = self.store.load_registration_snapshot(self.account_id, self.email)["http_observation"]
        self.assertTrue(http["native_defaults_not_observed"])
        self.assertEqual("execute_boundary_effective_device_headers", http["observation_scope"])
        self.assertIs(http["wire_verified"], False)
        self.assertEqual("auth.openai.com", http["requests"][0]["host"])
        self.assertEqual("POST", http["requests"][0]["method"])
        self.assertEqual("chrome146", http["requests"][0]["emulation"])
        self.assertEqual([{"code": "capture_failed", "error_type": "ValueError"}], http["diagnostics"])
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
        self.assertNotEqual(first["id"], self.store.save_snapshot(self.account_id, self.email, self.snapshot)["id"])

    def test_later_legacy_import_does_not_replace_latest_actual_operation(self):
        self.snapshot.update(capture_kind="operation", operation="password_reset")
        actual = self.store.save_snapshot(self.account_id, self.email, self.snapshot)
        legacy = copy.deepcopy(self.snapshot)
        legacy.update(
            operation="legacy_import",
            captured_at=None,
            profile_source="legacy_account_device_profiles",
            kernel_build=None,
            generator_version=None,
        )
        imported = self.store.save_snapshot(self.account_id, self.email, legacy)
        self.assertGreater(imported["id"], actual["id"])
        self.assertEqual(actual["id"], self.store.load_latest_operation_snapshot(self.account_id, self.email)["id"])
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
                env = dict(
                    os.environ, SENTINEL_PROTOCOL="1", SENTINEL_DEVICE_SNAPSHOT_PATH=str(path / "device_snapshot.json")
                )
                start = {
                    "v": 1,
                    "type": "start",
                    "data": {
                        "email": self.email,
                        "device_id": "native-probe-device",
                        "device_probe_url": f"http://127.0.0.1:{server.server_port}/",
                    },
                }
                completed = subprocess.run(
                    [binary, "device-probe", "--protocol"],
                    input=json.dumps(start) + "\n",
                    text=True,
                    capture_output=True,
                    timeout=30,
                    env=env,
                )
                self.assertEqual(0, completed.returncode, "native device-probe process failed")
                emitted = [json.loads(line) for line in completed.stdout.splitlines() if line.startswith("{")]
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
                for field in (
                    "raw_payload",
                    "vm_observation",
                    "kernel_build",
                    "http_observation",
                    "captured_at",
                    "device_id",
                    "emulation",
                ):
                    self.assertEqual(actual[field], loaded[field], field)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=5)

    def test_partial_unknowns_remain_unknown_and_metadata_contains_no_device_values(self):
        self.snapshot.update(registration_driver=None, kernel_build=None, generator_version=None, emulation=None)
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
        device_snapshots_devicesnapshotstoretests_cases2_transaction_facts1.caller_first_write_initializes_in_the_same_transaction_facts_1()

        class AbortTransaction(Exception):
            pass

        with patch.object(self.store, "_READY_KEY", None):
            with self.assertRaises(AbortTransaction):
                device_snapshots_transaction_facts1.caller_first_write_initializes_in_the_same_transaction_facts_2(
                    AbortTransaction, self.snapshot
                )
            observed_1, observed_2 = (
                device_snapshots_database_facts1.caller_first_write_initializes_in_the_same_transaction_facts_2()
            )
            self.assertIsNone(observed_1)
            self.assertEqual(0, observed_2)
            self.store.init()
