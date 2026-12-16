"""统一刷新入口的新请求兼容与冻结选择器边界。"""
import os
import unittest
from unittest.mock import patch

from config import account as account_config
from core.accounts.liveness import service
from core.accounts.liveness.settings import (
    migrate_refresh_snapshot, normalize_refresh_request, retired_refresh_snapshot,
)
from core.auth.twofa import plan_twofa_context


class ProtocolRefreshSelectionTests(unittest.TestCase):
    def test_new_request_aliases_use_one_protocol_driver(self):
        for alias in (None, "", "protocol", "legacy", "current", "protocol_current", "v1", "v2", "v3", "2", "protocol_v3"):
            with self.subTest(alias=alias):
                self.assertEqual("protocol", service._resolve_refresh_driver(alias))
                self.assertEqual("protocol", normalize_refresh_request(alias))
        self.assertIsNone(service._refresh_driver_request(None))
        self.assertIsNone(service._refresh_protocol_version("protocol"))
        self.assertEqual("v2", service._refresh_protocol_version("protocol_v2"))

    def test_legacy_environment_cannot_select_new_implementation(self):
        with patch.dict(os.environ, {
            "OPENAI_PROTOCOL_VERSION": "v1", "ACCOUNT_TOKEN_REFRESH_DRIVER": "protocol_v2",
            "ACCOUNT_AUTH_V2_ENABLED": "false",
        }), patch.object(account_config, "ACCOUNT_AT_REFRESH_DRIVER", "protocol"):
            self.assertEqual("protocol", service._resolve_refresh_driver())

    def test_selected_rust_and_roxy_remain_independent(self):
        for alias, expected in (("rust", "rust"), ("sentinel_rs", "rust"), ("roxy", "browser_roxy")):
            with self.subTest(alias=alias):
                self.assertEqual(expected, service._resolve_refresh_driver(alias))
                self.assertFalse(retired_refresh_snapshot({"refresh_protocol_version": "v1"}, alias))
                self.assertEqual(expected, service.submission.driver_for_account({"email_invalid": True}, expected))

    def test_frozen_protocol_versions_require_new_run(self):
        for snapshot, driver in (({}, "v1"), ({"refresh_driver": "protocol_v2"}, None),
                                 ({"refresh_driver": "protocol", "refresh_protocol_version": "v3"}, None),
                                 ({"protocol_version": "v1"}, "protocol")):
            with self.subTest(snapshot=snapshot, driver=driver):
                self.assertTrue(retired_refresh_snapshot(snapshot, driver))
        self.assertFalse(retired_refresh_snapshot({"refresh_driver": "protocol", "auth_profile_mode": "current"}))
        self.assertFalse(retired_refresh_snapshot({}))

    def test_parent_rust_does_not_hide_a_frozen_python_refresh_child(self):
        from core.bulk_operations.refresh_compatibility import frozen_refresh_retired
        frozen = {
            "at_refresh_driver": "rust", "refresh_at_enabled": True,
            "child_execution": {"refresh_at": {"refresh_driver": "protocol_v2"}},
        }
        self.assertTrue(frozen_refresh_retired("account_completion", frozen))
        self.assertFalse(retired_refresh_snapshot(frozen, "rust"))
        migrated = migrate_refresh_snapshot(frozen)
        self.assertEqual("rust", migrated["at_refresh_driver"])
        self.assertEqual("protocol", migrated["child_execution"]["refresh_at"]["refresh_driver"])
        self.assertFalse(frozen_refresh_retired("account_completion", migrated))

    def test_new_run_migration_preserves_other_frozen_policies(self):
        snapshot = {
            "at_refresh_driver": "protocol_v2", "protocol_version": "v2", "auth_v2_enabled": True,
            "auth_profile_mode": "account_stable", "refresh_at_country": "US", "refresh_at_proxy_mode": "same_as_registration",
            "child_execution": {"refresh_at": {"refresh_driver": "v3", "refresh_protocol_version": "v3"},
                                "codex": {"oauth_driver": "rust"}},
        }
        migrated = migrate_refresh_snapshot(snapshot)
        self.assertEqual("protocol", migrated["at_refresh_driver"])
        self.assertNotIn("protocol_version", migrated)
        self.assertNotIn("auth_v2_enabled", migrated)
        for key in ("auth_profile_mode", "refresh_at_country", "refresh_at_proxy_mode"):
            self.assertEqual(snapshot[key], migrated[key])
        self.assertEqual({"refresh_driver": "protocol", "auth_profile_mode": "current"}, migrated["child_execution"]["refresh_at"])
        self.assertEqual(snapshot["child_execution"]["codex"], migrated["child_execution"]["codex"])
        self.assertEqual("v3", snapshot["child_execution"]["refresh_at"]["refresh_protocol_version"])

    def test_unknown_new_driver_is_rejected_before_account_read(self):
        with patch.object(service.db, "get_account") as lookup:
            result = service.enqueue_account_live_check(
                account_id=7, email="fixture@example.test", force_refresh=True, driver="unsupported",
            )
        self.assertFalse(result["accepted"])
        self.assertEqual("refresh_driver_invalid", result["error_code"])
        lookup.assert_not_called()

    def test_missing_historical_driver_cannot_follow_new_default(self):
        for key, driver_key in (("protocol_version", "at_refresh_driver"),
                                ("refresh_protocol_version", "refresh_driver")):
            with self.subTest(key=key):
                migrated = migrate_refresh_snapshot({key: "v2", "refresh_at_country": "GB"})
                self.assertEqual("protocol", migrated[driver_key])
                self.assertEqual("current", migrated["auth_profile_mode"])
                self.assertEqual("GB", migrated["refresh_at_country"])

    def test_plan_retry_resolves_old_version_before_current_driver_fill(self):
        from core.accounts.plans.handlers import legacy_retry_snapshot
        migrated = legacy_retry_snapshot(
            {"refresh_protocol_version": "v1"},
            {"refresh_driver": "rust", "refresh_at_country": "GB"},
            ("refresh_driver", "refresh_at_country"),
        )
        self.assertEqual("protocol", migrated["refresh_driver"])
        self.assertEqual("GB", migrated["refresh_at_country"])

    def test_twofa_contract_does_not_become_refresh_selection(self):
        plan = plan_twofa_context("auto", has_access_token=False, browser_session_required=False)
        self.assertEqual("protocol", plan.executor)
        self.assertEqual("protocol_reauth", plan.auth_source)
        with self.assertRaises(ValueError):
            normalize_refresh_request("api")


if __name__ == "__main__":
    unittest.main()
