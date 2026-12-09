# -*- coding: utf-8 -*-
import unittest
from unittest.mock import patch

from core.codex import oauth as codex_oauth
from core.auth.protocol.openai_auth import AccountUnusableError, detect_account_unusable_response_body


class CodexDeadAccountDetectionTests(unittest.TestCase):
    def test_detect_account_unusable_response_body_uses_error_code(self):
        self.assertEqual(
            detect_account_unusable_response_body('{"error":{"code":"account_deactivated"}}'),
            "account_deactivated",
        )
        self.assertEqual(
            detect_account_unusable_response_body('{"error":{"code":"account_deleted"}}'),
            "account_deleted",
        )
        self.assertEqual(detect_account_unusable_response_body('Your account has been deactivated.'), "")

    def test_structured_unusable_exception_marks_oauth_result_explicitly(self):
        with patch.object(codex_oauth, "BrowserSession"), patch.object(
            codex_oauth,
            "check_cancelled",
            side_effect=AccountUnusableError("账号已废", error_code="account_deactivated"),
        ):
            result = codex_oauth.run_codex_oauth(
                "dead@example.com",
                proxy="",
                force=True,
                driver_override="protocol",
            )

        self.assertEqual(result["status"], "deactivated")
        self.assertTrue(result["email_permanently_unusable"])
        self.assertEqual(result["account_unusable_error_code"], "account_deactivated")


if __name__ == "__main__":
    unittest.main()
