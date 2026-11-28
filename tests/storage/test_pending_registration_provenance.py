"""Pending registration driver comes from fenced task facts, never device data."""
from __future__ import annotations

import json
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.storage import postgres as pg, records, registration
from tests.support_pg import PostgresTestCase


class PendingRegistrationProvenanceTests(PostgresTestCase):
    def setUp(self):
        registration.reset_ready()
        registration.init()
        self.email = "pending-provenance@example.test"
        self.job_id = records.insert_row(records.JOBS, {
            "job_uuid": "pending-provenance", "email": self.email,
            "job_type": "registration", "status": "running",
            "config_snapshot": {"registration_driver": "protocol_oss_2"},
        })
        self.attempt = registration.ensure_attempt_for_job(self.job_id)
        self.run = registration.start_run(
            self.attempt["id"], job_id=self.job_id, action_type="registration",
            execution_id="fixture-execution", initial_status="running",
        )
        saved = registration.save_password_checkpoint(
            self.attempt["id"], email=self.email, password="fixture-private-password",
            state="confirmed", run_id=self.run["id"], execution_id="fixture-execution",
            account={"email_source": "generic_api"},
        )
        self.account_id = saved["account_id"]

    def fill(self, **overrides):
        from core.storage.accounts.registration_provenance import fill_pending_registration_driver

        arguments = {
            "attempt_id": self.attempt["id"], "run_id": self.run["id"],
            "job_id": self.job_id, "execution_id": "fixture-execution",
        }
        arguments.update(overrides)
        return fill_pending_registration_driver(
            self.account_id, self.email, "protocol_oss_2", **arguments,
        )

    def test_fills_missing_driver_from_job_and_preserves_all_existing_account_values(self):
        before = records.get_row(records.ACCOUNTS, self.account_id)
        result = self.fill()
        self.assertEqual({"updated": True, "reason": "recorded"}, result)
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual("protocol_oss_2", after.pop("registration_driver"))
        source = after.pop("registration_driver_source")
        self.assertEqual({
            "kind": "managed_registration_checkpoint", "attempt_id": self.attempt["id"],
            "run_id": self.run["id"], "job_id": self.job_id,
            "execution_id": "fixture-execution",
        }, source)
        self.assertGreaterEqual(after.pop("updated_at"), before.pop("updated_at"))
        self.assertEqual(before, after)
        self.assertEqual({"updated": False, "reason": "already_recorded"}, self.fill())

    def test_existing_account_driver_conflict_is_never_overwritten(self):
        for field in ("top", "extra"):
            with self.subTest(field=field):
                current = records.get_row(records.ACCOUNTS, self.account_id)
                extra = json.loads(current["extra_json"])
                extra["registration_driver"] = "roxy" if field == "extra" else ""
                records.patch_row(records.ACCOUNTS, self.account_id, {
                    "registration_driver": "roxy" if field == "top" else "",
                    "extra_json": json.dumps(extra),
                })
                before = records.get_row(records.ACCOUNTS, self.account_id)
                self.assertEqual({"updated": False, "reason": "source_conflict"}, self.fill())
                self.assertEqual(before, records.get_row(records.ACCOUNTS, self.account_id))

    def test_resume_and_existing_completed_accounts_are_not_attributed(self):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET action_type='registration_resume' WHERE id=%s",
                        (self.run["id"],))
        self.assertEqual({"updated": False, "reason": "not_new_registration"}, self.fill())
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('registration_runs')} SET action_type='registration' WHERE id=%s",
                        (self.run["id"],))
        records.patch_row(records.ACCOUNTS, self.account_id, {"access_token": "fixture-existing-at"})
        self.assertEqual({"updated": False, "reason": "not_pending_account"}, self.fill())
        self.assertNotIn("registration_driver", records.get_row(records.ACCOUNTS, self.account_id))

    def test_conflicting_or_missing_managed_driver_source_is_rejected(self):
        records.patch_row(records.JOBS, self.job_id, {
            "config_snapshot": {"registration_driver": "sentinel_rs"},
        })
        self.assertEqual({"updated": False, "reason": "source_conflict"}, self.fill())
        records.patch_row(records.JOBS, self.job_id, {"config_snapshot": {}})
        self.assertEqual({"updated": False, "reason": "driver_source_missing"}, self.fill())
        self.assertNotIn("registration_driver", records.get_row(records.ACCOUNTS, self.account_id))

    def test_conflicting_attempt_driver_is_not_hidden_by_matching_job_driver(self):
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET driver='sentinel_rs' WHERE id=%s",
                        (self.attempt["id"],))
        self.assertEqual({"updated": False, "reason": "source_conflict"}, self.fill())
        self.assertNotIn("registration_driver", records.get_row(records.ACCOUNTS, self.account_id))

    def test_malformed_existing_driver_is_preserved_and_malformed_source_rejected(self):
        records.patch_row(records.ACCOUNTS, self.account_id, {"registration_driver": 123})
        before = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual({"updated": False, "reason": "source_conflict"}, self.fill())
        self.assertEqual(before, records.get_row(records.ACCOUNTS, self.account_id))
        records.patch_row(records.ACCOUNTS, self.account_id, {"registration_driver": ""})
        records.patch_row(records.JOBS, self.job_id, {"config_snapshot": {"registration_driver": {"invalid": True}}})
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET driver='protocol_oss_2' WHERE id=%s",
                        (self.attempt["id"],))
        self.assertEqual({"updated": False, "reason": "source_conflict"}, self.fill())
        self.assertEqual("", records.get_row(records.ACCOUNTS, self.account_id)["registration_driver"])

    def test_stale_execution_and_wrong_account_binding_are_rejected(self):
        self.assertEqual({"updated": False, "reason": "execution_mismatch"},
                         self.fill(execution_id="stale-execution"))
        with pg.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {pg.qualified('registration_attempts')} SET account_id=NULL WHERE id=%s",
                        (self.attempt["id"],))
        self.assertEqual({"updated": False, "reason": "account_binding_mismatch"}, self.fill())
        self.assertNotIn("registration_driver", records.get_row(records.ACCOUNTS, self.account_id))

    def test_lifecycle_records_pending_origin_after_otp_failure_from_real_managed_facts(self):
        from core.registration.protocol_oss_2.lifecycle import run_protocol_oss_2_lifecycle

        session = SimpleNamespace(
            proxy="http://fixture.invalid", close=lambda: None,
            _registration_capture_account_id=self.account_id,
            _registration_device_snapshot={
                "capture_kind": "registration", "operation": "registration",
                "registration_driver": "snapshot-must-not-decide-account-origin",
            },
        )
        facts = {
            "attempt_id": self.attempt["id"], "run_id": self.run["id"],
            "job_id": self.job_id, "execution_id": "fixture-execution",
        }
        before = records.get_row(records.ACCOUNTS, self.account_id)
        with (
            patch("core.email.provider.validate_email_source", return_value="generic_api"),
            patch("core.registration.service.report_job_progress"),
            patch("core.registration.service.registration_fact_context", return_value=facts),
            patch("core.email.provider.retain_email"),
            patch("core.accounts.device_capture.persist_captured_snapshot", return_value={"ok": True}),
        ):
            result = run_protocol_oss_2_lifecycle(
                self.email, "Fixture", proxy=session.proxy, email_source="generic_api",
                _session_factory=lambda **kwargs: session,
                _flow_runner=Mock(side_effect=TimeoutError("fixture email no mail")),
            )
        self.assertFalse(result["success"])
        account = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual("protocol_oss_2", account.pop("registration_driver"))
        self.assertEqual(facts, {
            key: value for key, value in account.pop("registration_driver_source").items()
            if key != "kind"
        })
        self.assertGreaterEqual(account.pop("updated_at"), before.pop("updated_at"))
        self.assertEqual(before, account)
