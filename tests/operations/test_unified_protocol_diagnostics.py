"""统一协议认证的原因目录、历史展示与网络证据边界。"""
import unittest

from core.network.at_transport_classification import result_network_failure as classify_network_result
from core.network.at_transport_recovery import result_network_failure
from core.operations.diagnostics.adapters.accounts_health import liveness_observation
from core.operations.diagnostics.catalog import DIAGNOSTIC_OPERATIONS, get_reason
from core.operations.diagnostics.labels import OPERATION_LABELS
from core.operations.error_labels import label_for_code
from core.operations.errors import classify_task_error


class UnifiedProtocolDiagnosticTests(unittest.TestCase):
    def test_unified_and_historical_unknown_causes_keep_registered_display(self):
        for code, display in (
            ("protocol_auth_unknown_error", "AUTH-PROTOCOL-005"),
            ("protocol_v2_unknown_error", "AUTH-PROTOCOL-001"),
            ("protocol_v3_unknown_error", "AUTH-PROTOCOL-003"),
        ):
            with self.subTest(code=code):
                reason = get_reason(code)
                self.assertEqual(("diagnostics", "missing"), (reason.category, reason.specificity))
                self.assertEqual(reason.short_label, label_for_code("cause_display_code", display))
                result = classify_task_error(
                    code, task_type="token_refresh", error_code=code, result_summary={"cause_code": code},
                )
                self.assertEqual(code, result["cause_code"])
                self.assertEqual(display, result["cause_display_code"])

    def test_unified_auth_operation_survives_diagnostic_projection(self):
        self.assertIn("protocol_auth", DIAGNOSTIC_OPERATIONS)
        self.assertEqual("协议认证", OPERATION_LABELS["protocol_auth"])
        observation = liveness_observation(
            {"ok": False, "error": "protocol_auth_unknown_error"}, status="failed", refresh=True,
            diagnostics={"operation": "protocol_auth"},
        )
        self.assertEqual("protocol_auth_unknown_error", observation["primary"]["reason_code"])
        self.assertEqual("protocol_auth", observation["primary"]["location"]["operation"])

    def test_retired_snapshot_and_password_session_policy_have_explicit_causes(self):
        for code in ("refresh_protocol_snapshot_retired", "password_verification_requires_fresh_session"):
            with self.subTest(code=code):
                reason = get_reason(code)
                self.assertEqual(("configuration", "identified"), (reason.category, reason.specificity))
                self.assertEqual(reason.short_label, label_for_code("cause_code", code))

    def test_network_reexport_and_structured_protocol_evidence(self):
        self.assertIs(classify_network_result, result_network_failure)
        failure = result_network_failure({
            "ok": False, "error": "protocol_auth_unknown_error",
            "auth_diagnostics": {"operation": "protocol_auth", "failure_kind": "transport_error",
                                 "exception_type": "ConnectionError", "response_observed": False},
        })
        self.assertEqual({"failure_kind": "transport_error", "exception_type": "ConnectionError",
                          "response_observed": False}, failure)
        self.assertIsNone(result_network_failure({"ok": False, "error": "protocol_auth_unknown_error"}))

    def test_unified_wrapper_does_not_turn_business_rejection_into_network_recovery(self):
        for result in (
            {"error": "protocol_auth_unknown_error", "http_status": 429},
            {"error": "password_rejected", "http_status": 503},
            {"error": "refresh_protocol_snapshot_retired", "auth_diagnostics": {
                "operation": "protocol_auth", "failure_kind": "transport_error", "exception_type": "ConnectionError",
            }},
            {"error": "password_verification_requires_fresh_session", "http_status": 503},
            {"error": "protocol_auth_unknown_error", "auth_diagnostics": {
                "operation": "protocol_auth", "failure_kind": "http_error", "http_status": 503,
                "auth_error": {"code": "invalid_password", "type": "server_error"},
            }},
        ):
            with self.subTest(result=result):
                self.assertIsNone(result_network_failure({"ok": False, **result}))
