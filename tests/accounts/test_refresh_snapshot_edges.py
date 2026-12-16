"""刷新选择器迁移只发生于新提交和新 Run，历史回执继续保留。"""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from core.accounts import bulk_receipts, operation_settings
from core.accounts.plans.handlers import legacy_retry_snapshot
from core.operations import task_center_retry


class RefreshSnapshotEdgesTests(TestCase):
    def test_plan_retry_removes_selector_and_preserves_frozen_policies(self):
        original = {"refresh_driver": "protocol_v2", "refresh_protocol_version": "v2",
                    "plan_check_timeout": 7, "refresh_at_country": "JP", "twofa_driver": "browser"}
        before = deepcopy(original)
        result = legacy_retry_snapshot(original, {"refresh_driver": "rust"}, ("refresh_driver",))
        self.assertEqual("protocol", result["refresh_driver"])
        self.assertNotIn("refresh_protocol_version", result)
        self.assertEqual("current", result["auth_profile_mode"])
        self.assertEqual(7, result["plan_check_timeout"])
        self.assertEqual("JP", result["refresh_at_country"])
        self.assertEqual("browser", result["twofa_driver"])
        self.assertEqual(before, original)

    def test_execution_projection_does_not_migrate_a_frozen_snapshot(self):
        frozen = {"at_refresh_driver": "protocol_v2", "protocol_version": "v2"}
        result = operation_settings.completion_settings_from_snapshot(frozen, fallback={"password_enabled": False})
        self.assertEqual("protocol_v2", result["at_refresh_driver"])
        self.assertEqual("v2", result["protocol_version"])

    def test_new_fallback_submission_migrates_without_mutating_inputs(self):
        frozen = {"at_refresh_driver": "protocol_v3", "protocol_version": "v3", "refresh_at_country": "JP"}
        result = operation_settings.legacy_runtime_snapshot(frozen)
        self.assertEqual("protocol", result["at_refresh_driver"])
        self.assertNotIn("protocol_version", result)
        self.assertEqual("JP", result["refresh_at_country"])
        self.assertEqual("protocol_v3", frozen["at_refresh_driver"])

    def test_bulk_receipt_keeps_historical_version_and_new_receipt_omits_it(self):
        for selector, driver, version in (("v1", "legacy", "v1"), ("v2", "protocol_v2", "v2"),
                                           ("v3", "protocol_v3", "v3")):
            with self.subTest(selector=selector):
                result = bulk_receipts.receipt_details("token", {
                    "refresh_driver": selector, "config_snapshot": {"config_snapshot_revision": "old"}})
                self.assertEqual(driver, result["refresh_driver"])
                self.assertEqual(version, result["protocol_version"])
        result = bulk_receipts.receipt_details("token", {"refresh_driver": "protocol"})
        self.assertEqual("protocol", result["refresh_driver"])
        self.assertNotIn("protocol_version", result)

    def test_non_python_bulk_receipt_ignores_old_global_version(self):
        for driver in ("rust", "browser_roxy"):
            with self.subTest(driver=driver):
                result = bulk_receipts.receipt_details("token", {
                    "refresh_driver": driver, "config_snapshot": {"refresh_protocol_version": "v2"}})
                self.assertEqual(driver, result["refresh_driver"])
                self.assertNotIn("protocol_version", result)

    def test_task_center_plan_new_run_migration_keeps_source_and_original(self):
        frozen = {"auto_refresh_at_enabled": True, "refresh_driver": "protocol_v2",
                  "refresh_protocol_version": "v2", "auth_profile_mode": "account_stable",
                  "countries": ["JP"], "refresh_at_proxy_mode": "pool"}
        original = deepcopy(frozen)
        task = {"id": 3, "runs": [{"id": 17, "data": {"config_snapshot": frozen}}]}
        updates, unavailable = task_center_retry._prepare(task, "plan", {}, {}, {})
        self.assertIsNone(unavailable)
        snapshot = updates["config_snapshot"]
        self.assertEqual("protocol", snapshot["refresh_driver"])
        self.assertNotIn("refresh_protocol_version", snapshot)
        self.assertEqual("account_stable", snapshot["auth_profile_mode"])
        self.assertEqual(["JP"], snapshot["countries"])
        self.assertEqual("pool", snapshot["refresh_at_proxy_mode"])
        self.assertEqual({"source_run_id": 17, "reason": "unified_protocol"}, updates["refresh_protocol_migration"])
        self.assertEqual(original, frozen)

    def test_task_center_runtime_new_run_migrates_child_only_at_retry_boundary(self):
        frozen = {"password_enabled": False, "child_execution": {"refresh_at": {
            "refresh_driver": "v2", "refresh_protocol_version": "v2", "refresh_at_country": "JP"}}}
        task = {"id": 3, "last_run_id": 17, "task_type": "account_completion", "data": {"config_snapshot": frozen}}
        with (patch.object(task_center_retry, "completion_plan", return_value={"missing_steps": ["refresh_at"]}),
              patch.object(operation_settings, "completion_deployment_unavailable", return_value=None)):
            updates, unavailable = task_center_retry._prepare(task, "runtime", {}, {}, {})
        self.assertIsNone(unavailable)
        child = updates["config_snapshot"]["child_execution"]["refresh_at"]
        self.assertEqual("protocol", child["refresh_driver"])
        self.assertEqual("JP", child["refresh_at_country"])
        self.assertNotIn("refresh_protocol_version", child)
        self.assertEqual("v2", frozen["child_execution"]["refresh_at"]["refresh_driver"])
