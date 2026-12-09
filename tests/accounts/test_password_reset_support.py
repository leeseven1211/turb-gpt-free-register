# -*- coding: utf-8 -*-
"""协议改密外围 helper 契约测试。"""
from __future__ import annotations

import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.accounts.password_setup.reset_support import (
    ProtocolPasswordResetError,
    classify_reset_mailbox_error,
    check_reset_mailbox,
    check_reset_response,
    generate_reset_password,
)


class PasswordResetPasswordGenerationTests(unittest.TestCase):
    def test_generates_independent_fourteen_character_password_with_all_classes(self):
        first = generate_reset_password()
        second = generate_reset_password()

        self.assertEqual(14, len(first))
        self.assertNotEqual(first, second)
        self.assertRegex(first, r"[A-Z]")
        self.assertRegex(first, r"[a-z]")
        self.assertRegex(first, r"\d")
        self.assertRegex(first, r"[^A-Za-z0-9]")

    def test_never_reuses_the_old_password_or_fixed_register_password(self):
        with patch("config.register.REGISTER_PASSWORD", "FixedRegisterPassword!", create=True):
            password = generate_reset_password("FixedRegisterPassword!")

        self.assertNotEqual("FixedRegisterPassword!", password)


class PasswordResetResponseTests(unittest.TestCase):
    def test_accepts_json_object_on_success(self):
        response = _Response(200, {"continue_url": "/next"})

        self.assertEqual({"continue_url": "/next"}, check_reset_response(response, stage="validate_otp"))

    def test_allows_empty_reset_success_body(self):
        response = _Response(200, text="")

        self.assertEqual({}, check_reset_response(response, stage="reset"))

    def test_allows_empty_send_otp_success_body(self):
        response = _Response(200, text="")

        self.assertEqual({}, check_reset_response(response, stage="send_otp"))

    def test_rejects_explicit_failure_inside_http_200_for_each_reset_stage(self):
        for stage in ("send_otp", "validate_otp", "reset"):
            for payload, cause in (
                ({"error": {"code": "invalid_auth_step", "message": "private-message"}}, "invalid_auth_step"),
                ({"errors": [{"code": "invalid_otp"}]}, "invalid_otp"),
                ({"success": False}, "remote_success_false"),
                ({"error": {"message": "private-message"}}, "remote_error"),
            ):
                with self.subTest(stage=stage, payload=payload):
                    with self.assertRaises(ProtocolPasswordResetError) as raised:
                        check_reset_response(_Response(200, payload), stage=stage, result_unknown=stage == "reset")
                    self.assertEqual(
                        "password_reset_otp_rejected" if stage == "validate_otp" else "password_reset_rejected",
                        raised.exception.code,
                    )
                    self.assertEqual(cause, raised.exception.cause_code)
                    self.assertEqual(stage == "reset", raised.exception.request_unknown)
                    self.assertEqual(200, raised.exception.detail["http_status"])
                    self.assertNotIn("private-message", str(raised.exception))

    def test_error_object_code_takes_precedence_over_top_level_metadata(self):
        response = _Response(400, {
            "code": "page_metadata", "type": "response_metadata",
            "error": {"code": "invalid_auth_step"},
        })
        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="send_otp")
        self.assertEqual("invalid_auth_step", raised.exception.cause_code)

    def test_http_200_cooldown_is_explicit_rejection_with_unlock_detail(self):
        response = _Response(200, {
            "code": "page_metadata",
            "error": {"code": "sensitive_action_cooldown", "retryAfter": 120, "private_token": "private-value"},
        })
        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="reset", result_unknown=True)
        self.assertEqual("password_reset_cooldown", raised.exception.code)
        self.assertEqual("sensitive_action_cooldown", raised.exception.cause_code)
        self.assertTrue(raised.exception.retryable)
        self.assertTrue(raised.exception.request_unknown)
        self.assertEqual(120, raised.exception.detail["retryAfter"])
        self.assertNotIn("private_token", raised.exception.detail)

    def test_keeps_compatible_object_success_without_inventing_a_positive_contract(self):
        for payload in (
            {}, {"success": True}, {"success": 0}, {"success": "false"},
            {"error": None, "errors": []}, {"challenge": None},
            {"page": {"type": "email_otp_verification"}, "continue_url": "/email-verification"},
        ):
            with self.subTest(payload=payload):
                self.assertEqual(payload, check_reset_response(_Response(200, payload), stage="send_otp"))

    def test_requires_json_object_for_empty_validate_otp_success_body(self):
        response = _Response(200, text="")

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="validate_otp")

        self.assertEqual("password_reset_response_invalid", raised.exception.code)

    def test_rejects_malformed_success_body_without_leaking_body(self):
        response = _Response(200, text="otp=123456 password=private-secret")

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="validate_otp")

        self.assertEqual("password_reset_response_invalid", raised.exception.code)
        self.assertEqual("validate_otp", raised.exception.stage)
        self.assertNotIn("123456", str(raised.exception))
        self.assertNotIn("private-secret", str(raised.exception))

    def test_extracts_remote_cooldown_code_and_marks_rate_limit_retryable(self):
        response = _Response(429, {"error": {"code": "sensitive_action_cooldown"}})

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="password_reset")

        self.assertEqual("password_reset_cooldown", raised.exception.code)
        self.assertEqual("sensitive_action_cooldown", raised.exception.cause_code)
        self.assertTrue(raised.exception.retryable)
        self.assertFalse(raised.exception.request_unknown)

    def test_final_reset_cooldown_is_explicit_and_keeps_remote_unlock_fields(self):
        response = _Response(429, {
            "error": {
                "code": "sensitive_action_cooldown",
                "cooldownAction": "wait",
                "unlockAt": "2026-11-27T12:00:00Z",
                "retryAfter": 120,
                "private_token": "must-not-copy",
            },
        })

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="reset", result_unknown=True)

        self.assertEqual("password_reset_cooldown", raised.exception.code)
        self.assertFalse(raised.exception.request_unknown)
        self.assertEqual("wait", raised.exception.detail["cooldownAction"])
        self.assertEqual("2026-11-27T12:00:00Z", raised.exception.detail["unlockAt"])
        self.assertEqual(120, raised.exception.detail["retryAfter"])
        self.assertNotIn("private_token", raised.exception.detail)

    def test_python_cooldown_detail_survives_public_projection_without_fake_endpoint(self):
        from core.accounts import operation_results

        response = _Response(429, {
            "error": {
                "code": "sensitive_action_cooldown",
                "cooldownAction": "password_change",
                "retryAfter": "120",
                "unlockAt": "2026-11-27T12:00:00Z",
                "private_token": "must-not-copy",
            },
        })
        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="reset", result_unknown=True)

        projected = operation_results.safe_operation_result({
            "ok": False,
            "status": "failed",
            "error": "password_reset_cooldown",
            "cause_diagnostics": raised.exception.detail,
        }).summary
        self.assertEqual(429, projected["cause_diagnostics"]["http_status"])
        self.assertEqual("sensitive_action_cooldown", projected["cause_diagnostics"]["remote_error_code"])
        self.assertEqual("password_change", projected["cause_diagnostics"]["cooldownAction"])
        self.assertEqual("120", projected["cause_diagnostics"]["retryAfter"])
        self.assertNotIn("endpoint", projected["cause_diagnostics"])
        self.assertNotIn("private_token", repr(projected))

    def test_cooldown_fields_follow_selected_error_instead_of_sibling_metadata(self):
        response = _Response(429, {
            "retryAfter": 120, "unlockAt": "root-unlock",
            "error": {"code": "sensitive_action_cooldown", "retryAfter": 30},
            "errors": [{"code": "other_error", "retryAfter": 999, "cooldownUntil": "unrelated-sibling"}],
            "details": {"unlockAt": "unrelated-details", "cooldownAction": "unrelated-action"},
        })

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="reset", result_unknown=True)

        self.assertEqual("sensitive_action_cooldown", raised.exception.cause_code)
        self.assertEqual({
            "http_status": 429, "remote_error_code": "sensitive_action_cooldown",
            "retryAfter": 30, "unlockAt": "root-unlock",
        }, raised.exception.detail)
        self.assertFalse(raised.exception.request_unknown)

    def test_cooldown_selection_preserves_string_details_and_bounded_code_shapes(self):
        cases = (
            (
                {"error": "SENSITIVE_ACTION_COOLDOWN", "retryAfter": 31,
                 "errors": [{"code": "other_error", "retryAfter": 999}]},
                "sensitive_action_cooldown", 31,
            ),
            (
                {"code": "not a code", "retryAfter": 100,
                 "details": {"errorCode": "sensitive_action_cooldown", "retryAfter": 32}},
                "sensitive_action_cooldown", 32,
            ),
            (
                {"errors": {"type": "sensitive_action_cooldown", "retryAfter": 33}},
                "sensitive_action_cooldown", 33,
            ),
            (
                {"error": {"errors": [
                    {"code": "sensitive_action_cooldown", "retryAfter": 34},
                    {"code": "other_error", "retryAfter": 999},
                ]}},
                "sensitive_action_cooldown", 34,
            ),
            (
                {"code": "sensitive_action_cooldown", "retryAfter": 35,
                 "errors": [None] * 8 + [{"code": "sensitive_action_cooldown", "retryAfter": 999}],
                 "error": {"errors": [{"error": {
                     "code": "sensitive_action_cooldown", "retryAfter": 999,
                 }}]}},
                "sensitive_action_cooldown", 35,
            ),
            (
                {"retryAfter": 100, "error": {"retryAfter": 36}},
                "http_429", 36,
            ),
            (
                {"code": "sensitive_action_cooldown", "retryAfter": 37,
                 "error": {"retryAfter": 999}},
                "sensitive_action_cooldown", 37,
            ),
            (
                {"error": {"code": "rate_limited", "retryAfter": 38},
                 "errors": [{"code": "sensitive_action_cooldown", "retryAfter": 999}]},
                "rate_limited", 38,
            ),
        )
        for payload, cause, retry_after in cases:
            with self.subTest(payload=payload):
                with self.assertRaises(ProtocolPasswordResetError) as raised:
                    check_reset_response(_Response(429, payload), stage="send_otp")
                self.assertEqual(cause, raised.exception.cause_code)
                self.assertEqual(retry_after, raised.exception.detail["retryAfter"])
                self.assertTrue(raised.exception.retryable)
                self.assertFalse(raised.exception.request_unknown)

    def test_classifies_rate_limit_even_when_error_body_is_not_json(self):
        response = _Response(429, text="gateway unavailable")

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="send_otp")

        self.assertEqual("password_reset_rate_limited", raised.exception.code)
        self.assertEqual("http_429", raised.exception.cause_code)
        self.assertTrue(raised.exception.retryable)

    def test_distinguishes_otp_rejection_from_password_reset_rejection(self):
        otp = _Response(401, {"error": {"code": "invalid_otp"}})
        reset = _Response(403, {"error": {"code": "password_not_allowed"}})

        with self.assertRaises(ProtocolPasswordResetError) as otp_error:
            check_reset_response(otp, stage="validate_otp")
        with self.assertRaises(ProtocolPasswordResetError) as reset_error:
            check_reset_response(reset, stage="reset")

        self.assertEqual("password_reset_otp_rejected", otp_error.exception.code)
        self.assertEqual("invalid_otp", otp_error.exception.cause_code)
        self.assertEqual("password_reset_rejected", reset_error.exception.code)
        self.assertEqual("password_not_allowed", reset_error.exception.cause_code)

    def test_marks_final_server_failure_unknown_without_using_unknown_as_cause(self):
        response = _Response(502, {"error": {"code": "upstream_unavailable"}})

        with self.assertRaises(ProtocolPasswordResetError) as raised:
            check_reset_response(response, stage="reset", result_unknown=True)

        self.assertEqual("password_reset_request_unknown", raised.exception.code)
        self.assertEqual("upstream_unavailable", raised.exception.cause_code)
        self.assertTrue(raised.exception.retryable)
        self.assertTrue(raised.exception.request_unknown)
        self.assertNotEqual("request_unknown", raised.exception.cause_code)


class PasswordResetMailboxTests(unittest.TestCase):
    def test_invalid_mailbox_keeps_explicit_classification_without_retry(self):
        from core.email.generic_api.client import GenericApiMailError

        raised = classify_reset_mailbox_error(
            GenericApiMailError("邮箱不存在或已撤销", error_code="email_resource_invalid"),
        )

        self.assertEqual("email_resource_invalid", raised.code)
        self.assertEqual("email_resource_invalid", raised.cause_code)
        self.assertEqual("wait_otp", raised.stage)
        self.assertFalse(raised.retryable)
        self.assertFalse(raised.request_unknown)

    def test_classifies_no_mail_as_retryable_otp_timeout(self):
        from core.email.generic_api.client import GenericApiMailError

        raised = classify_reset_mailbox_error(
            GenericApiMailError("无新邮件", error_code="email_otp_no_mail"),
        )

        self.assertEqual("password_reset_otp_timeout", raised.code)
        self.assertEqual("email_otp_no_mail", raised.cause_code)
        self.assertEqual("wait_otp", raised.stage)
        self.assertTrue(raised.retryable)

    def test_classifies_gptmail_timeout_exception_as_retryable_otp_timeout(self):
        from core.email.gptmail.client import GPTMailError

        raised = classify_reset_mailbox_error(
            GPTMailError("等待 GPTMail 验证码超时: unit@example.test"),
        )

        self.assertEqual("password_reset_otp_timeout", raised.code)
        self.assertTrue(raised.retryable)

    def test_classifies_cloudflare_timeout_exception_as_retryable_otp_timeout(self):
        from core.email.cloudflare.client import CFTempMailError

        raised = classify_reset_mailbox_error(
            CFTempMailError("等待 Cloudflare 验证码超时: unit@example.test"),
        )

        self.assertEqual("password_reset_otp_timeout", raised.code)
        self.assertTrue(raised.retryable)

    def test_classifies_outlook_timeout_exception_as_retryable_otp_timeout(self):
        from core.email.outlook.client import OutlookClientError

        raised = classify_reset_mailbox_error(
            OutlookClientError("等待 unit@example.test 的 OTP 超时（>180s）。"),
        )

        self.assertEqual("password_reset_otp_timeout", raised.code)
        self.assertTrue(raised.retryable)

    def test_classifies_rate_limit_server_parse_and_auth_without_raw_details(self):
        cases = [
            (SimpleNamespace(error_code="butler_http_429", status_code=429), "password_reset_rate_limited", True),
            (SimpleNamespace(error_code="butler_transport_failed", status_code=503), "password_reset_otp_mailbox_unavailable", True),
            (SimpleNamespace(error_code="butler_response_not_json", status_code=200), "password_reset_otp_parse_failed", True),
            (SimpleNamespace(error_code="source_authentication_failed", status_code=401), "password_reset_otp_auth_failed", False),
        ]
        for original, expected_code, retryable in cases:
            with self.subTest(expected_code=expected_code):
                raised = classify_reset_mailbox_error(original, stage="wait_otp")
                self.assertEqual(expected_code, raised.code)
                self.assertEqual(original.error_code, raised.cause_code)
                self.assertEqual(retryable, raised.retryable)
                self.assertNotIn("butler-secret", str(raised))

    def test_preserves_expired_resource_classification(self):
        from core.email.generic_api.client import GenericApiMailError

        raised = classify_reset_mailbox_error(
            GenericApiMailError("过期", error_code="email_resource_expired"),
            stage="mailbox",
        )

        self.assertEqual("email_resource_expired", raised.code)
        self.assertFalse(raised.retryable)
        self.assertEqual("mailbox", raised.stage)

    def test_generic_api_context_is_checked_without_claiming_or_networking(self):
        account = SimpleNamespace(email="unit@example.test", expires_at=None, expires_at_epoch=None)
        with (
            patch("core.email.provider.resolve_email_source", return_value="generic_api"),
            patch("core.email.generic_api.client.get_account_context", return_value=account) as get_context,
            patch("core.email.resource_lifetime.require_usable") as require_usable,
            patch("core.email.email_butler.client.get_account_context", side_effect=AssertionError("不应检查 Butler")),
        ):
            self.assertIsNone(check_reset_mailbox("unit@example.test"))

        get_context.assert_called_once_with("unit@example.test")
        require_usable.assert_called_once_with(account)

    def test_expired_generic_api_context_is_a_known_non_retryable_mailbox_error(self):
        from core.email.generic_api.client import GenericApiMailError

        error = GenericApiMailError("expired", error_code="email_resource_expired")
        with (
            patch("core.email.provider.resolve_email_source", return_value="generic_api"),
            patch("core.email.generic_api.client.get_account_context", side_effect=error),
        ):
            with self.assertRaises(ProtocolPasswordResetError) as raised:
                check_reset_mailbox("unit@example.test")

        self.assertEqual("email_resource_expired", raised.exception.code)
        self.assertFalse(raised.exception.retryable)

    def test_butler_context_requires_original_identity_and_accepts_future_lease(self):
        account = SimpleNamespace(
            email="unit@example.test",
            acquisition_id="original-acquisition",
            lease_id="lse_original",
            leased_until=(datetime.now(timezone.utc) + timedelta(minutes=5)).isoformat(),
        )
        with (
            patch("core.email.provider.resolve_email_source", return_value="email_butler"),
            patch("core.email.generic_api.client.get_account_context", return_value=None),
            patch("core.email.email_butler.client.get_account_context", return_value=account),
        ):
            self.assertIsNone(check_reset_mailbox("unit@example.test"))

    def test_missing_butler_identity_is_rejected_without_new_lease(self):
        account = SimpleNamespace(email="unit@example.test", acquisition_id="", lease_id="")
        with (
            patch("core.email.provider.resolve_email_source", return_value="email_butler"),
            patch("core.email.generic_api.client.get_account_context", return_value=None),
            patch("core.email.email_butler.client.get_account_context", return_value=account),
            patch("core.email.email_butler.client.restore_account_context") as restore,
        ):
            with self.assertRaises(ProtocolPasswordResetError) as raised:
                check_reset_mailbox("unit@example.test")

        self.assertEqual("email_identity_missing", raised.exception.code)
        restore.assert_not_called()

    def test_other_original_mailbox_source_is_left_to_its_provider(self):
        with (
            patch("core.email.provider.resolve_email_source", return_value="outlook") as resolve,
            patch("core.email.generic_api.client.get_account_context") as generic,
            patch("core.email.email_butler.client.get_account_context") as butler,
            patch("core.email.email_butler.client.restore_account_context") as restore,
        ):
            self.assertIsNone(check_reset_mailbox("unit@example.test"))

        resolve.assert_called_once_with("unit@example.test", fallback=False)
        generic.assert_not_called()
        butler.assert_not_called()
        restore.assert_not_called()

    def test_unknown_original_mailbox_source_is_left_to_existing_provider(self):
        with patch("core.email.provider.resolve_email_source", return_value=None) as resolve:
            self.assertIsNone(check_reset_mailbox("unit@example.test"))

        resolve.assert_called_once_with("unit@example.test", fallback=False)


class _Response:
    def __init__(self, status_code, payload=None, *, text=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text if text is not None else json.dumps(payload)

    def json(self):
        if self._payload is RuntimeError:
            raise ValueError("invalid json")
        if self._payload is None:
            raise ValueError("empty")
        return self._payload
