"""纯协议补密码的执行、准入和持久任务接入。"""
from tests.storage_support import internal_value_observations as values

import unittest
from unittest.mock import patch

from core.storage.operations import store as operation_store
from webui import runtime
from tests.accounts.password_setup_fixture import PasswordSetupFixture


class PasswordSetupReceiptTests(PasswordSetupFixture, unittest.TestCase):
    def test_protocol_rejection_is_not_changed_to_unknown_receipt(self):
        state, _detail = runtime._account_setup_receipt(
            42,
            "fixture@example.test",
            {"password"},
            {
                "ok": False,
                "status": "failed",
                "password_driver": "protocol",
                "password_setup": {
                    "ok": False,
                    "status": "failed",
                    "remote_receipt_state": "rejected",
                    "mutation_submitted": True,
                },
            },
        )
        self.assertEqual("rejected", state)

    def test_protocol_preflight_failure_preserves_not_submitted_evidence(self):
        state, detail = runtime._account_setup_receipt(
            42,
            "fixture@example.test",
            {"password"},
            {
                "ok": False,
                "status": "failed",
                "password_driver": "protocol",
                "password_setup": {
                    "ok": False,
                    "status": "failed",
                    "mutation_submitted": False,
                    "remote_receipt_state": "none",
                },
            },
        )
        self.assertEqual("not_submitted", state)
        self.assertIs(False, detail["mutation_submitted"])
        self.assertIs(False, detail["action_dispatched"])

    def test_protocol_partial_success_checks_only_completed_mutations(self):
        result = {
            "ok": False,
            "status": "partial_success",
            "password_driver": "protocol",
            "password_setup": {"ok": True, "status": "success", "remote_receipt_state": "confirmed"},
            "twofa_setup": {"ok": False, "status": "failed", "remote_receipt_state": "rejected"},
        }
        with patch.object(
            runtime.db, "get_account", return_value={"access_token": "fixture-at", "extra_json": {"account_password": "fixture-password", "account_password_state": "confirmed"}}
        ):
            state, detail = runtime._account_setup_receipt(42, "fixture@example.test", {"password", "twofa"}, result)
        self.assertEqual("confirmed", state)
        self.assertEqual({"password": True}, detail["local_readback_checks"])
        self.assertEqual("partial_success", runtime._safe_operation_result(result).status)

    def test_storage_preserves_only_password_policy_and_safe_outcome_metadata(self):
        value = values.scrub_operation_value(
            {
                "password_driver": "protocol",
                "password_enabled": True,
                "password_reset_enabled": False,
                "password_setup": {
                    "ok": True,
                    "status": "success",
                    "password": "fixture-raw-secret",
                    "password_driver": "protocol",
                    "cause_diagnostics": {
                        "operation": "email_otp_send",
                        "endpoint": "password_reset_send_otp",
                        "method": "POST",
                        "native_wreq_error": True,
                        "native_category": "request",
                        "private_artifact_written": True,
                        "exception_text": "private-text",
                    },
                },
                "account_password": "fixture-raw-secret",
                "login_password": "fixture-raw-secret",
                "password": "fixture-raw-secret",
                "local_readback_checks": {"password": True},
            }
        )
        self.assertEqual("protocol", value["password_driver"])
        self.assertTrue(value["password_setup"]["ok"])
        self.assertEqual(
            "password_reset_send_otp",
            value["password_setup"]["cause_diagnostics"]["endpoint"],
        )
        self.assertNotIn("exception_text", value["password_setup"]["cause_diagnostics"])
        self.assertEqual({"password": True}, value["local_readback_checks"])
        self.assertNotIn("fixture-raw-secret", str(value))

    def test_storage_drops_unrecognized_nested_password_diagnostics(self):
        for diagnostics in (
            {"exception_text": "fixture-private-error"},
            {"operation": "email_otp_send", "exception_text": "fixture-private-error"},
            {"endpoint": "password_reset_send_otp", "exception_text": "fixture-private-error"},
        ):
            with self.subTest(diagnostics=diagnostics):
                value = values.scrub_operation_value({
                    "password_setup": {"ok": False, "cause_diagnostics": diagnostics},
                })
                self.assertNotIn("cause_diagnostics", value["password_setup"])
                self.assertNotIn("fixture-private-error", str(value))

    def test_native_cooldown_diagnostics_survive_public_and_storage_projection(self):
        from core.accounts import operation_results

        diagnostics = {
            "endpoint": "password_reset",
            "operation": "password_reset",
            "source": "native_password_reset",
            "stage": "reset",
            "http_status": 429,
            "remote_error_code": "sensitive_action_cooldown",
            "cooldown_action": "wait",
            "retry_after": "120",
            "unlock_at": "2026-11-27T12:00:00Z",
            "cooldownUntil": "not-a-date",
            "retryAfter": -1,
            "private_token": "fixture-private-token",
            "body": "fixture-private-body",
        }
        result = operation_results.safe_operation_result({
            "ok": False,
            "status": "failed",
            "error": "password_reset_cooldown",
            "cause_code": "sensitive_action_cooldown",
            "password_setup": {
                "ok": False,
                "cause_diagnostics": diagnostics,
            },
            "cause_diagnostics": diagnostics,
        })

        public = result.summary
        assert public["cause_diagnostics"]["retry_after"] == "120"
        assert public["cause_diagnostics"]["unlock_at"] == "2026-11-27T12:00:00Z"
        assert public["password_setup"]["cause_diagnostics"]["cooldown_action"] == "wait"
        assert "private_token" not in repr(public)
        assert "fixture-private-body" not in repr(public)
        assert "cooldownUntil" not in public["cause_diagnostics"]
        assert "retryAfter" not in public["cause_diagnostics"]

        stored = values.scrub_operation_value({
            "password_setup": {
                "ok": False,
                "cause_diagnostics": diagnostics,
            },
        })
        assert stored["password_setup"]["cause_diagnostics"]["retry_after"] == "120"
        assert stored["password_setup"]["cause_diagnostics"]["unlock_at"] == "2026-11-27T12:00:00Z"
        assert "private_token" not in repr(stored)
        assert "fixture-private-body" not in repr(stored)

    def test_native_cooldown_diagnostics_reject_malformed_types_without_raising(self):
        from core.accounts.password_setup.transport_diagnostics import (
            native_password_reset_failure_diagnostics,
            safe_password_reset_request_diagnostics,
        )

        base = {
            "endpoint": "password_reset",
            "operation": "password_reset",
            "source": "native_password_reset",
            "stage": "reset",
            "http_status": 429,
            "remote_error_code": "sensitive_action_cooldown",
            "retryAfter": "120",
        }
        for key, value in (
            ("native_category", []),
            ("native_source", {}),
            ("exception_type", []),
            ("remote_error_code", {}),
        ):
            with self.subTest(key=key):
                candidate = dict(base)
                candidate[key] = value
                safe = safe_password_reset_request_diagnostics(candidate)
                assert isinstance(safe, dict)
                assert key not in safe

        malformed_stage = dict(base, stage={})
        malformed_safe = safe_password_reset_request_diagnostics(malformed_stage)
        assert isinstance(malformed_safe, dict)
        assert "stage" not in malformed_safe
        cycle = {}
        cycle["cycle"] = cycle
        assert isinstance(
            safe_password_reset_request_diagnostics(dict(base, nested=cycle)),
            dict,
        )
        assert native_password_reset_failure_diagnostics({
            "cause_code": [],
            "stage": {},
            "http_status": 429,
            "detail": {"retryAfter": "120"},
        }) is None
