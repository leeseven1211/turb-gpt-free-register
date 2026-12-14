from __future__ import annotations
import json
from core.storage.accounts import password_recovery as store
from tests.storage_support import account_record_fixtures
from tests.accounts.password_setup_samples import matching_session

"""协议补密码的真实私有检查点、执行围栏及服务编排。"""





class PasswordSetupServiceTestsCases2:
    def test_service_passes_route_callbacks_and_keeps_unknown_password_checkpoint(self):
        from unittest.mock import Mock

        supplier, network_failed = Mock(return_value="fixture-route"), Mock()

        def login(email, **kwargs):
            self.assertIs(supplier, kwargs["proxy_supplier"])
            failure = RuntimeError("Proxy CONNECT aborted")
            kwargs["on_network_failure"](failure)
            network_failed.assert_called_once_with(failure)
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "session": matching_session(email)}, object())

        def add(_session, _email, _password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_request_unknown", "密码提交回执未知",
                True, proxy_transport_failed=True)

        result = self.run_service(add, login=login, proxy_supplier=supplier, on_network_failure=network_failed)
        self.assertFalse(result["ok"])
        self.assertTrue(result["proxy_transport_failed"])
        self.assertTrue(result["mutation_submitted"])
        self.assertEqual("unknown", store.resume_password_recovery(**self.owner).state)
        self.assertNotIn("account_password", self.extra())

    def test_service_persists_before_dispatch_and_only_confirms_after_response(self):
        def add(session, email, password, **kwargs):
            cp = store.resume_password_recovery(**self.owner)
            self.assertEqual(password, cp.password)
            self.assertEqual("prepared", cp.state)
            self.assertNotIn("account_password", self.extra())
            kwargs["on_dispatched"]()
            self.assertEqual("started", store.resume_password_recovery(**self.owner).state)
            kwargs["on_confirmed"]()
            return {"ok": True}
        result = self.run_service(add)
        self.assertTrue(result["ok"])
        self.assertEqual("confirmed", result["remote_receipt_state"])
        self.assertTrue(self.extra()["account_password"])
        self.assertEqual("fresh-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])
        self.assertEqual("accepted", account_record_fixtures.snapshot_account(self.account_id)["last_password_auth_status"])
        self.assertNotIn(self.extra()["account_password"], json.dumps(result))
        self.assertNotIn("fresh-token", json.dumps(result))

    def test_verified_password_finishes_success_without_adding_or_replacing_it(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42", "preserved": 42}),
            "totp_secret": "fixture-totp-secret",
        })
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "verified", "auth_method": "password_mfa_totp",
                "session": matching_session(email)}, object())
        def forbidden(*args, **kwargs):
            self.fail("已验证原密码不应再调用添加密码")
        events = []
        result = self.run_service(forbidden, login=login, report=lambda **event: events.append(event))
        self.assertTrue(result["ok"])
        self.assertEqual("success", result["status"])
        self.assertEqual("原密码有效", result["message"])
        self.assertTrue(result["password_verified"])
        self.assertFalse(result["password_added"])
        self.assertFalse(result["mutation_submitted"])
        self.assertEqual("confirmed", result["remote_receipt_state"])
        account = account_record_fixtures.snapshot_account(self.account_id)
        self.assertEqual("verified", account["last_password_auth_status"])
        self.assertEqual("Existing-pass-42", self.extra()["account_password"])
        self.assertEqual("fixture-totp-secret", account["totp_secret"])
        self.assertIn(("set_password", "success", "原密码有效，已验证"),
            [(e["stage"], e["state"], e["message"]) for e in events])
        self.assertNotIn("Existing-pass-42", json.dumps(result))
        self.assertNotIn("fresh-token", json.dumps(result))

    def test_password_method_or_saved_value_without_verified_result_does_not_shortcut(self):
        for status in (None, "skipped", "rejected", "unknown"):
            with self.subTest(status=status):
                account_record_fixtures.update_account(self.account_id, {
                    "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
                })
                called = []
                def login(email, **kwargs):
                    return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                        "password_auth_status": status, "auth_method": "password_mfa_totp",
                        "session": matching_session(email)}, object())
                def add(_session, _email, _password, **kwargs):
                    called.append(True)
                    kwargs["on_dispatched"]()
                    kwargs["on_confirmed"]()
                result = self.run_service(add, login=login)
                self.assertTrue(result["ok"])
                self.assertEqual([True], called)
                self.assertFalse(result["password_verified"])

    def test_verified_password_without_token_does_not_confirm_or_add(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
        })
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True,
                "password_auth_status": "verified", "session": {}}, object())
        result = self.run_service(lambda *a, **k: self.fail("未取得会话不得添加密码"), login=login)
        self.assertFalse(result["ok"])
        self.assertEqual("password_setup_session_missing", result["error_code"])
        self.assertNotEqual("confirmed", self.extra().get("account_password_state"))

    def test_verified_password_with_unbound_or_wrong_identity_never_confirms_or_adds(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42", "account_password_state": "candidate"}),
        })
        pending = self.prepare()
        invalid_sessions = ({}, matching_session("other@example.test"),
                            matching_session(self.email, "different-token"),
                            {"accessToken": "fresh-token", "user": {}},
                            {"user": {"email": self.email}})
        for info in invalid_sessions:
            with self.subTest(kind=tuple(info)):
                def login(email, **kwargs):
                    return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                        "password_auth_status": "verified", "session": info}, object())
                result = self.run_service(lambda *a, **k: self.fail("身份不匹配不得添加密码"), login=login)
                self.assertFalse(result["ok"])
                self.assertFalse(result["password_verified"])
                self.assertFalse(result["password_added"])
                self.assertEqual("password_recovery_session_context_invalid", result["error_code"])
                self.assertEqual("candidate", self.extra()["account_password_state"])
                self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])
                self.assertEqual(pending.password, store.resume_password_recovery(**self.owner).password)
                self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)

    def test_email_only_session_with_wrong_identity_does_not_submit_add_password(self):
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "skipped", "session": matching_session("other@example.test")}, object())
        result = self.run_service(lambda *a, **k: self.fail("异账号会话不可添加密码"), login=login)
        self.assertFalse(result["ok"])
        self.assertFalse(result["password_added"])
        self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_authentication_callback_without_success_does_not_confirm_or_add(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
        })
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": False, "access_token": "fresh-token",
                "password_auth_status": "verified", "session": matching_session(email)}, object())
        result = self.run_service(lambda *a, **k: self.fail("认证未完成不可添加密码"), login=login)
        self.assertFalse(result["ok"])
        self.assertFalse(result["password_verified"])
        self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_unmatched_session_preserves_an_earlier_unknown_password_submission(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42", "account_password_state": "candidate"}),
        })
        pending = self.transition(self.transition(self.prepare(), "started"), "unknown")
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "verified", "session": {}}, object())
        result = self.run_service(lambda *a, **k: self.fail("会话未对应不得重复添加密码"), login=login)
        self.assertFalse(result["ok"])
        self.assertFalse(result["password_verified"])
        self.assertEqual("unknown", result["remote_receipt_state"])
        self.assertEqual("password_recovery_session_context_invalid", result["error_code"])
        resumed = store.resume_password_recovery(**self.owner)
        self.assertEqual((pending.password, "unknown"), (resumed.password, resumed.state))
        self.assertEqual("old-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_verified_password_is_exposed_to_account_list_without_secrets(self):
        from webui.app import create_app
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
        })
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "verified", "auth_method": "password_mfa_totp",
                "session": matching_session(email)}, object())
        self.assertTrue(self.run_service(lambda *a, **k: self.fail("不得添加已有密码"), login=login)["ok"])
        client = create_app(auth_code="fixture-auth").test_client()
        response = client.get("/api/accounts?paged=1", headers={"X-Auth-Code": "fixture-auth"})
        self.assertEqual(200, response.status_code)
        account = next(r for r in response.get_json()["items"] if r["id"] == self.account_id)
        self.assertEqual("verified", account["last_password_auth_status"])
        self.assertTrue(account["has_account_password"])
        self.assertNotIn("Existing-pass-42", response.get_data(as_text=True))
        self.assertNotIn("fresh-token", response.get_data(as_text=True))

    def test_verified_original_password_does_not_resolve_unknown_candidate(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
        })
        cp = self.transition(self.transition(self.prepare(), "started"), "unknown")
        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "verified", "session": matching_session(email)}, object())
        result = self.run_service(lambda *a, **k: self.fail("不得重复添加未决密码"), login=login)
        self.assertEqual("unknown", result["remote_receipt_state"])
        self.assertEqual(cp.password, store.resume_password_recovery(**self.owner).password)
        self.assertEqual("unknown", store.resume_password_recovery(**self.owner).state)
        self.assertEqual("fresh-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])

    def test_authentication_failure_keeps_specific_safe_reason(self):
        for code, label in (("oauth_callback_failed", "登录回调未完成"), ("email_otp_failed", "登录邮箱验证码"),
                            ("mfa_rejected", "登录 2FA 验证未通过")):
            with self.subTest(code=code):
                result = self.run_service(lambda *a, **k: self.fail("认证失败不可提交密码"),
                    login=lambda *a, **k: {"ok": False, "error": code})
                self.assertIn(label, result["message"])
                self.assertEqual("password_setup_" + code, result["error_code"])
        result = self.run_service(lambda *a, **k: self.fail("需重置密码不可提交"), login=lambda *a, **k: {
            "ok": False, "error": "password_result_unknown", "auth_diagnostics": {
                "auth_error": {"code": "password_reset_required", "message": "cookie=PRIVATE"}},
        })
        self.assertEqual("password_setup_password_reset_required", result["error_code"])
        self.assertIn("远端要求重置密码", result["message"])
        self.assertNotIn("PRIVATE", json.dumps(result))

    def test_invalid_mailbox_in_password_login_keeps_specific_task_error(self):
        from core.operations.errors import classify_task_error

        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42", "preserved": 42}),
        })
        result = self.run_service(lambda *a, **k: self.fail("邮箱失效不可提交密码"), login=lambda *a, **k: {
            "ok": False, "error": "email_otp_failed", "auth_diagnostics": {
                "operation": "email_otp", "failure_kind": "mailbox_error",
                "mailbox_error_code": "email_resource_invalid", "otp_received": False,
            },
        })
        projected = classify_task_error(
            result["message"], task_type="password_setup", error_code=result["error_code"], result_summary=result,
        )
        self.assertEqual("email_resource_invalid", projected["code"])
        self.assertEqual("MAIL-RESOURCE-004", projected["display_code"])
        self.assertEqual("邮箱失效：邮箱不存在或已撤销", projected["summary"])
        self.assertEqual("email_resource_invalid", result["diagnostic"]["primary"]["reason_code"])
        self.assertFalse(result["mutation_submitted"])
        self.assertFalse(result["action_dispatched"])
        self.assertEqual("Existing-pass-42", self.extra()["account_password"])
        self.assertEqual("active", account_record_fixtures.snapshot_account(self.account_id)["account_status"])
