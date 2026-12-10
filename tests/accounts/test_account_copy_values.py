# -*- coding: utf-8 -*-
"""批量复制字段遵循已保存账号状态，不依赖当前分页。"""
from __future__ import annotations

import unittest


class AccountCopyValueTests(unittest.TestCase):
    def test_email_uses_saved_value_and_trims_whitespace(self):
        from webui.route_helpers import _account_secret_value

        self.assertEqual(_account_secret_value({"email": "  account@example.test\n"}, "email"), "account@example.test")
        self.assertEqual(_account_secret_value({}, "email"), "")


    def test_existing_fields_keep_their_copy_format_and_unknown_fields_are_rejected(self):
        from webui.route_helpers import _account_secret_value

        row = {"email": "account@example.test", "access_token": " token ", "copy_line": "existing-line", "totp_secret": "secret", "extra_json": {"account_password": "password"}}
        for field, expected in (("access_token", " token "), ("copy_line", "existing-line"), ("totp_secret", "secret"), ("account_password", "password"), ("account_password_line", "account@example.test----password")):
            with self.subTest(field=field):
                self.assertEqual(_account_secret_value(row, field), expected)
        with self.assertRaisesRegex(ValueError, "email"):
            _account_secret_value(row, "unsupported")
