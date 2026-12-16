"""统一协议刷新只呈现本轮实际认证事实。"""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from core.accounts.liveness.execution_reporting import attach_execution_result
from core.accounts.liveness.reporting import _report_protocol_v2_refresh, _report_refresh_finished
from core.accounts.liveness.result_projection import (
    _live_terminal_summary, _safe_refresh_auth_diagnostics, _safe_refresh_cause_code,
)


class UnifiedRefreshReportingTests(unittest.TestCase):
    def _stages(self, result):
        reporter = Mock()
        _report_protocol_v2_refresh(reporter, result, diagnostics_for=_safe_refresh_auth_diagnostics)
        return {
            call.args[0]: (call.args[1], call.args[2])
            for call in reporter.stage.call_args_list
        }

    def test_cached_session_does_not_claim_password_or_challenge_success(self):
        stages = self._stages({
            "ok": True, "live_check_driver": "protocol", "auth_method": "session_cookie",
            "session_reused": True, "password_auth_status": "verified",
            "mfa_status": "success", "email_otp_status": "success",
        })
        for name in ("login_password", "mfa_challenge", "email_otp"):
            with self.subTest(stage=name):
                self.assertEqual("skipped", stages[name][0])
        self.assertEqual("success", stages["token"][0])

    def test_completed_challenges_survive_later_session_failure(self):
        stages = self._stages({
            "ok": False, "live_check_driver": "protocol", "auth_method": "password_mfa",
            "password_auth_status": "verified", "mfa_status": "success",
            "email_otp_status": "skipped", "error": "session_fetch_failed",
            "auth_diagnostics": {"operation": "session_fetch", "failure_kind": "missing_token"},
        })
        self.assertEqual("success", stages["login_password"][0])
        self.assertEqual("success", stages["mfa_challenge"][0])
        self.assertEqual("skipped", stages["email_otp"][0])
        self.assertEqual("failed", stages["token"][0])

    def test_canonical_and_rust_use_challenge_reporter(self):
        for driver in ("protocol", "rust"):
            with self.subTest(driver=driver):
                report_protocol = Mock()
                reporter = Mock()
                result = {"ok": True, "live_check_driver": driver, "auth_method": "session_cookie"}
                _report_refresh_finished(
                    reporter, result, driver, report_roxy_password=Mock(),
                    report_protocol_refresh=report_protocol, cause_code_for=lambda value: None,
                )
                report_protocol.assert_called_once_with(reporter, result)
                reporter.stage.assert_not_called()

    def test_new_result_does_not_receive_version_selector(self):
        result = {"ok": True, "live_check_driver": "protocol"}
        project = Mock()
        entry = SimpleNamespace(_attach_auth_projection=project, _refresh_result_is_unknown=lambda value: False)
        attach_execution_result(
            entry, result, force_refresh=True, selected_refresh_driver="protocol",
            routes=SimpleNamespace(view={}),
        )
        self.assertEqual("protocol", result["token_refresh_driver"])
        self.assertNotIn("protocol_version", result)
        project.assert_called_once_with(result, auth_method="protocol")

    def test_terminal_summary_preserves_only_historical_version(self):
        version_for = Mock(return_value="v2")
        for driver in ("protocol", "rust", "browser_roxy"):
            with self.subTest(driver=driver):
                summary = _live_terminal_summary(
                    {"ok": True}, driver, cause_code_for=lambda value: None,
                    protocol_version_for=version_for, diagnostics_for=lambda value: None,
                )
                self.assertNotIn("protocol_version", summary)
        version_for.assert_not_called()
        historical = _live_terminal_summary(
            {"ok": False}, "protocol_v2", cause_code_for=lambda value: None,
            protocol_version_for=version_for, diagnostics_for=lambda value: None,
        )
        self.assertEqual("v2", historical["protocol_version"])

    def test_new_and_historical_diagnostics_remain_safe(self):
        for operation in ("protocol_auth", "protocol_v2_auth", "protocol_v3_auth"):
            with self.subTest(operation=operation):
                self.assertEqual({"operation": operation}, _safe_refresh_auth_diagnostics({
                    "operation": operation, "credential": "must-not-be-projected",
                }))
        for code in ("protocol_auth_unknown_error", "refresh_protocol_snapshot_retired", "protocol_v2_unknown_error"):
            with self.subTest(code=code):
                self.assertEqual(code, _safe_refresh_cause_code({"error": code}))


if __name__ == "__main__":
    unittest.main()
