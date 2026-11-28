# -*- coding: utf-8 -*-
"""Legacy evidence import is partial operation history, never registration."""
import importlib
import json
import os
import stat
import tempfile
from pathlib import Path
from unittest.mock import patch

from cryptography.fernet import Fernet
from psycopg import sql

from core.storage import postgres as pg, records
from core.storage.accounts import device_profiles, device_snapshots
from tests.support_pg import PostgresTestCase


class DeviceSnapshotEvidenceBackfillTests(PostgresTestCase):
    def setUp(self):
        self.tool = importlib.import_module("tools.migrations.backfill_device_snapshot_evidence")
        self.key = Fernet.generate_key().decode()
        env = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": self.key})
        env.start()
        self.addCleanup(env.stop)
        cache = patch.object(device_snapshots, "_READY_KEY", None)
        cache.start()
        self.addCleanup(cache.stop)
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        records.init()
        self.email = "evidence@example.test"
        self.account_id = records.insert_row(records.ACCOUNTS, {
            "email": self.email, "registration_driver": "protocol_oss_2",
            "extra_json": {"device_id": "mixed-other-device",
                           "browser_profile": {"screen_width": 777}},
        })
        self.profile = {
            "screen_width": 1440, "screen_height": 900, "screen": "1440x900",
            "sec_ch_ua_arch": "", "ua_arch": "x86", "window_outer_width": 0,
            "webgl_vendor": "Historical GPU",
        }
        device_profiles.save_profile(self.account_id, self.email, {
            "device_id": "historical-device", "browser_profile": self.profile,
            "impersonate": "chrome146",
        }, origin="refresh_at_rust")
        self.when = "2026-11-20T00:00:00+00:00"
        with pg.connect() as conn:
            conn.execute(
                f"UPDATE {pg.qualified('account_device_profiles')} SET updated_at=%s WHERE account_id=%s",
                (self.when, self.account_id),
            )
        self.config = self.tool.Config(pg.database_url(), self.schema, self.key, "fixture-local")

    def run_tool(self, name="receipt", *, apply=False, batch_size=1):
        return self.tool.run(self.config, self.root / f"{name}.json",
                             apply=apply, batch_size=batch_size)

    def rows(self):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {pg.qualified('account_device_profiles')} ORDER BY account_id")
            return cur.fetchall()

    def test_default_dry_run_is_read_only_and_coverage_receipt_has_no_device_values(self):
        with pg.connect() as conn:
            conn.execute(f"DROP TABLE IF EXISTS {pg.qualified('account_device_snapshots')}")
        before = self.rows()
        result = self.run_tool()
        self.assertEqual("dry_run", result["mode"])
        self.assertEqual({"candidate": 1}, result["results"])
        self.assertEqual(1, result["coverage"]["accounts"])
        self.assertEqual(0, result["coverage"]["with_registration"])
        self.assertEqual(0, result["coverage"]["with_operation"])
        self.assertEqual(before, self.rows())
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s)", (pg.qualified("account_device_snapshots"),))
            self.assertIsNone(cur.fetchone()[0])
        receipt = self.root / "receipt.json"
        self.assertEqual(0o600, stat.S_IMODE(receipt.stat().st_mode))
        for private in (self.email, "historical-device", "Historical GPU", "1440x900"):
            self.assertNotIn(private, receipt.read_text())

    def test_apply_imports_original_values_as_partial_operation_and_retries_are_idempotent(self):
        before = self.rows()
        result = self.run_tool("first", apply=True)
        self.assertEqual({"inserted": 1}, result["results"])
        loaded = device_snapshots.load_latest_operation_snapshot(self.account_id, self.email)
        self.assertEqual("operation", loaded["capture_kind"])
        self.assertEqual("legacy_import", loaded["operation"])
        self.assertEqual("legacy_account_device_profiles", loaded["profile_source"])
        self.assertEqual("protocol_oss_2", loaded["registration_driver"])
        self.assertEqual("rust", loaded["profile_driver"])
        self.assertEqual(self.profile, loaded["raw_payload"])
        self.assertEqual("historical-device", loaded["device_id"])
        self.assertIsNone(loaded["captured_at"])
        for key in ("kernel_build", "generator_version", "http_observation", "vm_observation"):
            self.assertIsNone(loaded[key])
        self.assertEqual(self.when, loaded["provenance"]["source_updated_at"])
        self.assertEqual("account_device_profiles.payload.browser_profile",
                         loaded["provenance"]["field_sources"]["raw_payload"])
        self.assertIsNone(device_snapshots.load_registration_snapshot(self.account_id, self.email))
        repeated = self.run_tool("again", apply=True)
        self.assertEqual({"existing": 1}, repeated["results"])
        self.assertEqual(before, self.rows())
        self.assertEqual(1, len(device_snapshots.list_snapshot_metadata(self.account_id, self.email)))
        self.assertEqual(1, repeated["coverage"]["with_operation"])
        self.assertEqual({"rust": 1}, repeated["coverage"]["raw_usable_profile_drivers"])
        self.assertEqual(1, repeated["coverage"]["missing_fields"]["kernel_build"])

    def test_unknown_source_never_infers_profile_driver_from_registration_driver(self):
        with pg.connect() as conn:
            conn.execute(f"UPDATE {pg.qualified('account_device_profiles')} SET source=%s",
                         ("legacy_extra_json",))
        self.run_tool(apply=True)
        loaded = device_snapshots.load_latest_operation_snapshot(self.account_id, self.email)
        self.assertEqual("protocol_oss_2", loaded["registration_driver"])
        self.assertEqual("unknown", loaded["profile_driver"])
        self.assertEqual("partial", loaded["observation_status"])
        self.assertIsNone(loaded["kernel_build"])

    def test_source_updated_marker_controls_new_evidence_and_existing_latest_is_preserved(self):
        self.run_tool("first", apply=True)
        before = self.rows()
        with pg.connect() as conn:
            conn.execute(
                f"UPDATE {pg.qualified('account_device_profiles')} SET updated_at=%s WHERE account_id=%s",
                ("2026-11-21T00:00:00+00:00", self.account_id),
            )
        changed = self.rows()
        self.assertNotEqual(before, changed)
        self.assertEqual({"inserted": 1}, self.run_tool("changed", apply=True)["results"])
        self.assertEqual(changed, self.rows())
        self.assertEqual(2, len(device_snapshots.list_snapshot_metadata(self.account_id, self.email)))

    def test_bad_ciphertext_and_email_binding_are_classified_while_other_accounts_continue(self):
        broken = records.insert_row(records.ACCOUNTS, {"email": "broken@example.test"})
        changed = records.insert_row(records.ACCOUNTS, {"email": "changed@example.test"})
        for account_id, email in ((broken, "broken@example.test"), (changed, "changed@example.test")):
            device_profiles.save_profile(account_id, email, {
                "device_id": "other-device", "browser_profile": self.profile,
            }, origin="refresh_at")
        with pg.connect() as conn:
            conn.execute(
                f"UPDATE {pg.qualified('account_device_profiles')} SET encrypted_payload=%s WHERE account_id=%s",
                ("invalid-ciphertext", broken),
            )
            conn.execute(f"UPDATE {pg.qualified('registered_accounts')} SET email=%s WHERE id=%s",
                         ("renamed@example.test", changed))
        result = self.run_tool(apply=True)
        self.assertEqual({"inserted": 1, "source_decryption_failed": 1,
                          "account_binding_changed": 1}, result["results"])
        self.assertTrue(result["completed"])
        self.assertEqual(3, len(result["items"]))
        self.assertEqual(2, result["coverage"]["without_operation"])

    def test_one_account_write_failure_rolls_back_only_that_account_and_continues(self):
        second = records.insert_row(records.ACCOUNTS, {"email": "reject@example.test"})
        third = records.insert_row(records.ACCOUNTS, {"email": "third@example.test"})
        for account_id, email in ((second, "reject@example.test"), (third, "third@example.test")):
            device_profiles.save_profile(account_id, email, {
                "device_id": "other-device", "browser_profile": self.profile,
            }, origin="refresh_at")
        device_snapshots.init()
        with pg.connect() as conn:
            conn.execute(sql.SQL("""
                CREATE FUNCTION {}() RETURNS trigger LANGUAGE plpgsql AS $body$
                BEGIN
                    IF NEW.account_id = {} THEN RAISE EXCEPTION 'private_trigger_failure'; END IF;
                    RETURN NEW;
                END $body$
            """).format(sql.Identifier(self.schema, "reject_evidence"), sql.Literal(second)))
            conn.execute(sql.SQL("""
                CREATE TRIGGER reject_evidence BEFORE INSERT ON {}
                FOR EACH ROW EXECUTE FUNCTION {}()
            """).format(sql.Identifier(self.schema, "account_device_snapshots"),
                        sql.Identifier(self.schema, "reject_evidence")))
        result = self.run_tool(apply=True)
        self.assertEqual({"inserted": 2, "database_account_failed": 1}, result["results"])
        self.assertIsNone(device_snapshots.load_latest_operation_snapshot(second, "reject@example.test"))
        self.assertIsNotNone(device_snapshots.load_latest_operation_snapshot(third, "third@example.test"))
        self.assertNotIn("private_trigger_failure", (self.root / "receipt.json").read_text())

    def test_accounts_without_legacy_device_rows_still_count_in_full_coverage(self):
        records.insert_row(records.ACCOUNTS, {"email": "missing@example.test"})
        result = self.run_tool()
        self.assertEqual(2, result["coverage"]["accounts"])
        self.assertEqual(2, result["coverage"]["without_registration"])
        self.assertEqual(2, result["coverage"]["without_operation"])
        self.assertEqual({"candidate": 1, "no_legacy_device_profile": 1}, result["results"])

    def test_production_config_cannot_be_authorized_by_tool_and_existing_receipt_is_preserved(self):
        config = self.tool.Config("dbname=turb_console", self.schema, self.key, "fixture", False)
        before = dict(os.environ)
        with self.assertRaisesRegex(self.tool.BackfillError, "production_instance_not_authorized"):
            self.tool.run(config, self.root / "blocked.json", apply=True)
        self.assertEqual(before, dict(os.environ))
        self.run_tool()
        original = (self.root / "receipt.json").read_bytes()
        with self.assertRaisesRegex(self.tool.BackfillError, "private_output_exists"):
            self.run_tool(apply=True)
        self.assertEqual(original, (self.root / "receipt.json").read_bytes())
