"""需改密状态只依赖明确远端事实，并尊重后续成功回执。"""
import unittest


class PasswordStatusTests(unittest.TestCase):
    def test_explicit_clear_suppresses_old_error_but_new_error_overrides_old_verified(self):
        from core.accounts.password_status import password_auth_status

        self.assertEqual("verified", password_auth_status({
            "last_password_auth_status": "verified", "last_auth_error_code": "",
            "live_check_error": "password_change_required",
        }))
        self.assertEqual("change_required", password_auth_status({
            "last_password_auth_status": "verified", "last_auth_error_code": "password_change_required",
        }))
        for error in ("password_rejected", "请重置密码后再试", "network_error"):
            self.assertIsNone(password_auth_status({"live_check_error": error}))

    def test_refresh_result_recognizes_structured_codes_and_retains_unresolved_requirement(self):
        from core.accounts.password_status import password_auth_changes

        for result in (
            {"error_code": "password_change_required"},
            {"error": "password_reset_required"},
            {"auth_diagnostics": {"auth_error": {"code": "password_reset_required"}}},
        ):
            self.assertEqual("change_required", password_auth_changes({}, {"ok": False, **result})["last_password_auth_status"])
        old = {"last_password_auth_status": "change_required"}
        self.assertEqual("change_required", password_auth_changes(old, {"password_auth_status": "skipped"})["last_password_auth_status"])
        self.assertEqual("verified", password_auth_changes(old, {"password_auth_status": "verified"})["last_password_auth_status"])
        self.assertEqual("session_fetch_failed", password_auth_changes(old, {
            "ok": False, "password_auth_status": "verified", "error": "session_fetch_failed",
        })["last_auth_error_code"])
