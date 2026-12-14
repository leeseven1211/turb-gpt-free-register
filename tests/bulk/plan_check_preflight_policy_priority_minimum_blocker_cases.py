"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations.bulk_execution_work import BulkExecutionWork
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from copy import deepcopy
from datetime import datetime
import uuid
from unittest.mock import Mock, patch
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support import bulk_record_facts
from tests.storage_support import plan_check_preflight_policy_scenario
from tests.storage_support import plan_check_preflight_policy_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class PlanCheckPreflightPolicyTestsPart1:
    def setUp(self):
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()

    def account(self, label, **changes):
        return bulk_record_facts.seed_accounts( [{
            "email": f"policy-{label}@example.test", "created_at": "2026-10-15T10:00:00",
            "updated_at": "2026-10-15T10:00:00", "plan_type": "free", "current_plan_type": "free",
            "plan_check_status": "success", "plan_check_ok": True, "plus_promo_kind": "none",
            "access_token": "synthetic-token", **changes,
        }])[0]

    def selection(self, ids, *, snapshot=None, operation="plan_check"):
        return bulk.create_selection(
            request_key=uuid.uuid4().hex, source={"kind": "ids", "ids": ids},
            operation_key=operation, config_revision="saved-policy-v1",
            config_snapshot={"auto_refresh_at_enabled": False} if snapshot is None else snapshot,
        )

    def freeze(self, selection, **kwargs):
        return freeze_account_selection(selection["id"], preflight_policy="plan_check_db_v1", **kwargs)

    def rows(self, selection):
        return plan_check_preflight_policy_scenario.rows_database_1(selection)

    def active_run(self, account_id, status="waiting"):
        identity = uuid.uuid4().hex
        with facts.scope_1():
            observed_1 = facts.active_run_facts_1(account_id, identity)
            task_id = observed_1["id"]
            observed_2 = facts.active_run_facts_2(account_id, identity, status, task_id)
            return int(observed_2["id"])

    def job(self, *, account_id=None, email="", status="pending", job_type="registration"):
        return bulk_record_facts.seed_registration_jobs( [{
            "job_uuid": uuid.uuid4().hex, "account_id": account_id, "email": email,
            "status": status, "job_type": job_type,
            "created_at": "2026-10-15T10:00:00", "updated_at": "2026-10-15T10:00:00",
        }])[0]

    def freeze_generic(self, selection, *, chunk_sizes=None):
        from core.bulk_operations import adapters

        saved = self.rows(selection)[0]["config_snapshot"]

        def preflight(targets, conn: BulkExecutionWork):
            if chunk_sizes is not None:
                chunk_sizes.append(len(targets))
            return adapters.preflight_many(targets, operation_key="plan_check", settings=saved, conn=conn)

        return freeze_account_selection(selection["id"], preflight=preflight, preflight_identity_only=True)

    def assert_complete_facts_equal(self, generic, selected):
        """Compare every persisted field, allowing only identity and clock changes."""
        facts = []
        for selection in (generic, selected):
            parent, targets = deepcopy(self.rows(selection))
            for target in targets:
                check = target["match_evidence"]["preflight"]
                self.assertEqual(target["id"], check["target_id"])
                self.assertEqual(parent["id"], target["selection_id"])
                self.assertEqual({"target_id", "status", "reason_code", "checked_at", "blocker_run_id"}, set(check))
                self.assertIsInstance(datetime.fromisoformat(check["checked_at"]), datetime)
                self.assertEqual(parent["selected_at"],
                                 datetime.fromisoformat(target["baseline"]["plan_check"]["frozen_at"]))
                # Separate selections must allocate separate true target IDs.
                # Business account IDs, ordinals, reasons and blockers stay exact.
                target["id"] = check["target_id"] = target["ordinal"]
                target["selection_id"] = 0
                check["checked_at"] = "<checked_at>"
                target["baseline"]["plan_check"]["frozen_at"] = "<selected_at>"
            parent["id"] = 0
            parent["request_key"] = "<request_key>"
            for field in ("selected_at", "preflight_at", "created_at", "updated_at", "expires_at", "next_attempt_at"):
                self.assertIsInstance(parent[field], datetime)
                parent[field] = f"<{field}>"
            facts.append((parent, targets))
        self.assertEqual(*facts)

    def test_priority_minimum_blocker_and_real_target_receipts(self):
        ready = self.account("ready")
        disabled = self.account("disabled", account_status="deactivated", email="", access_token="")
        no_email = self.account("no-email", email=" \t\n", access_token="")
        busy = self.account("busy", access_token="")
        registering = self.account("registering", access_token="")
        missing_token = self.account("missing-token", access_token="")
        missing = 900001
        self.active_run(disabled)
        self.active_run(no_email)
        first_blocker = self.active_run(busy, "waiting")
        self.active_run(busy, "running")
        self.active_run(missing)
        for account_id in (disabled, no_email, busy, registering, missing):
            self.job(account_id=account_id)
        selected = self.selection([missing, disabled, no_email, busy, registering, missing_token, ready, ready])
        # Shift target identities away from account IDs: receipt.target_id is
        # the target row ID, never the business account ID or ordinal.
        plan_check_preflight_policy_scenario.priority_minimum_blocker_and_real_target_receipts_database_15()
        frozen = self.freeze(selected)
        parent, targets = self.rows(selected)
        expected = [
            (missing, "not_executable", "account_missing", None),
            (disabled, "not_executable", "account_deactivated", None),
            (no_email, "not_executable", "account_email_missing", None),
            (busy, "waiting_account", "account_busy", first_blocker),
            (registering, "waiting_account", "registration_in_progress", None),
            (missing_token, "not_executable", "access_token_missing", None),
            (ready, "ready", None, None),
        ]
        self.assertEqual(7, frozen["target_count"])
        self.assertEqual({"ready": 1, "waiting_account": 2, "not_executable": 4}, frozen["preflight_summary"])
        self.assertEqual("ready", frozen["state"])
        self.assertEqual(parent["selected_at"], parent["preflight_at"])
        for ordinal, (target, (account_id, status, reason, blocker)) in enumerate(zip(targets, expected, strict=True), 1):
            self.assertEqual(account_id, target["target_id"])
            self.assertEqual(ordinal, target["ordinal"])
            self.assertGreater(target["id"], 7000)
            check = target["match_evidence"]["preflight"]
            self.assertEqual({"target_id", "status", "reason_code", "checked_at", "blocker_run_id"}, set(check))
            self.assertEqual((target["id"], status, reason, blocker),
                             (check["target_id"], check["status"], check["reason_code"], check["blocker_run_id"]))
            self.assertEqual(parent["selected_at"], datetime.fromisoformat(check["checked_at"]))
            self.assertEqual(parent["selected_at"], datetime.fromisoformat(target["baseline"]["plan_check"]["frozen_at"]))

    def test_complete_snapshot_and_saved_configuration_are_preserved(self):
        account_id = self.account("evidence", access_token="", password="synthetic-password", totp_secret="synthetic-totp",
            plan_last_success_at="saved-success", plan_check_countries=["JP"], plan_check_partial=False,
            plan_check_stale=False, plan_check_country_results=[{
                "country": "JP", "status": "success", "checked_at": "country-time",
                "result": {"ok": True, "private": "must-not-copy"}, "stale": False,
            }], account_promotions=[{
                "plan": "plus", "kind": "trial", "stale": False, "expired": False,
                "expires_at": "future", "private": "must-not-copy",
            }])
        selected = self.selection([account_id], snapshot={"auto_refresh_at_enabled": True, "marker": "saved"})
        with patch("core.bulk_operations.catalog.capture_settings", side_effect=AssertionError("must use saved settings")):
            self.freeze(selected)
        parent, targets = self.rows(selected)
        target = targets[0]
        self.assertEqual({"auto_refresh_at_enabled": True, "marker": "saved"}, parent["config_snapshot"])
        self.assertEqual({"email": "policy-evidence@example.test", "created_at": "2026-10-15T10:00:00"}, target["display_snapshot"])
        check = target["match_evidence"]["preflight"]
        self.assertEqual({"created_at": "2026-10-15T10:00:00", "promotion": "none", "reason_code": None,
                          "preflight": check}, target["match_evidence"])
        self.assertEqual("ready", check["status"])
        baseline = target["baseline"]
        stamp = baseline["plan_check"].pop("frozen_at")
        self.assertEqual(parent["selected_at"], datetime.fromisoformat(stamp))
        self.assertEqual({
            "plan_type": "free", "current_plan_type": "free", "promotion": "none",
            "has_password": True, "totp_enabled": True, "has_access_token": False,
            "codex_credential_state": None, "plan_check": {
                "product": "plus", "status": "success", "ok": True, "countries": ["JP"],
                "partial": False, "checked_at": "saved-success", "plus_offer_kind": "none", "stale": False,
                "country_results": [{"country": "JP", "status": "success", "checked_at": "country-time", "ok": True, "stale": False}],
                "promotions": [{"plan": "plus", "kind": "trial", "stale": False, "expired": False, "expires_at": "future"}],
            },
        }, baseline)

    def test_invalid_policy_callback_and_operation_are_rejected_without_writes(self):
        account_id = self.account("rejected")
        callback = Mock(side_effect=AssertionError("conflicting callback must not run"))
        for operation, kwargs in (
            ("plan_check", {"preflight_policy": "unknown_policy"}),
            ("plan_check", {"preflight_policy": "plan_check_db_v1", "preflight": callback}),
            ("token_refresh", {"preflight_policy": "plan_check_db_v1"}),
        ):
            with self.subTest(operation=operation, policy=kwargs["preflight_policy"]):
                selected = self.selection([account_id], operation=operation)
                before = self.rows(selected)
                with self.assertRaises(common.BulkError):
                    freeze_account_selection(selected["id"], **kwargs)
                self.assertEqual(before, self.rows(selected))
        callback.assert_not_called()

    def test_all_active_run_states_block_and_terminal_runs_do_not(self):
        ids, expected = [], []
        for status in ("queued", "running", "cancelling", "settling", "stopping", "waiting"):
            account_id = self.account(f"active-{status}")
            blocker = self.active_run(account_id, status)
            ids.append(account_id)
            expected.append(("waiting_account", "account_busy", blocker))
        for status in ("success", "failed", "cancelled", "attention_required"):
            account_id = self.account(f"terminal-{status}")
            self.active_run(account_id, status)
            ids.append(account_id)
            expected.append(("ready", None, None))
        selected = self.selection(ids)
        frozen = self.freeze(selected)
        self.assertEqual({"ready": 4, "waiting_account": 6, "not_executable": 0}, frozen["preflight_summary"])
        for target, wanted in zip(self.rows(selected)[1], expected, strict=True):
            receipt = target["match_evidence"]["preflight"]
            self.assertEqual(wanted, (receipt["status"], receipt["reason_code"], receipt["blocker_run_id"]))
