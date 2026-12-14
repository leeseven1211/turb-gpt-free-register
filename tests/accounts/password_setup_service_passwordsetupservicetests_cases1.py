from __future__ import annotations
import json
from unittest.mock import patch
from core.storage.accounts import password_recovery as store
from tests.storage_support import account_record_fixtures
from tests.accounts.password_setup_samples import matching_session

"""协议补密码的真实私有检查点、执行围栏及服务编排。"""





class PasswordSetupServiceTestsCases1:
    def test_real_authorize_403_continues_on_new_route_with_same_private_candidate(self):
        from http.cookiejar import CookieJar
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.accounts.password_setup import protocol, route_recovery
        from tests.accounts.test_password_setup_protocol import FakeSession, Response, PASSWORD_PAGE, CALLBACK

        pending = self.prepare()
        session = FakeSession(
            [Response({"csrfToken": "fixture-csrf"}), Response(status=403), Response(url=PASSWORD_PAGE)],
            [Response({"url": "https://auth.openai.com/oauth/authorize?state=fixture"}),
             Response({"page": {"type": "external_url"}, "continue_url": CALLBACK})],
        )
        session.proxy = "http://first.example:8080"
        session.chrome_identity = {"impersonate": "chrome"}
        session.session = SimpleNamespace(cookies=CookieJar(), timeout=20, close=Mock())
        session.protocol_traffic = None
        auth = {**self.reusable_session()[0], "access_token": "fresh-token"}
        calls = []

        def recover(failure, old_proxy):
            self.assertEqual("prepared", store.resume_password_recovery(**self.owner).state)
            self.assertEqual(pending.password, store.resume_password_recovery(**self.owner).password)
            calls.append((failure.operation, failure.http_status, old_proxy))
            return "http://second.example:8080"

        with patch.object(route_recovery, "Session", return_value=SimpleNamespace(close=Mock())), \
                patch.object(protocol, "_sentinel_headers", return_value={}):
            result = self.run_service(protocol.add_password, reuse=(auth, session), route_recover=recover)
        self.assertTrue(result["ok"], result)
        self.assertEqual([("authorize", 403, "http://first.example:8080")], calls)
        self.assertEqual(pending.password, self.extra()["account_password"])
        self.assertEqual("confirmed", self.extra()["account_password_state"])
        self.assertEqual(1, sum(url.endswith("/password/add") for _, url, _ in session.events))

    def test_real_unknown_final_password_post_keeps_checkpoint_without_replay(self):
        from http.cookiejar import CookieJar
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.accounts.password_setup import protocol
        from tests.accounts.test_password_setup_protocol import FakeSession, Response, PASSWORD_PAGE

        session = FakeSession(
            [Response({"csrfToken": "fixture-csrf"}), Response(url=PASSWORD_PAGE)],
            [Response({"url": "https://auth.openai.com/oauth/authorize?state=fixture"}), TimeoutError("可能已送达")],
        )
        session.proxy = "http://first.example:8080"
        session.chrome_identity = {"impersonate": "chrome"}
        session.session = SimpleNamespace(cookies=CookieJar(), timeout=20, close=Mock())
        session.protocol_traffic = None
        recover = Mock()
        with patch.object(protocol, "_sentinel_headers", return_value={}):
            result = self.run_service(
                protocol.add_password, reuse=(self.reusable_session()[0], session), route_recover=recover,
            )
        self.assertFalse(result["ok"])
        self.assertEqual("unknown", result["remote_receipt_state"])
        self.assertEqual("unknown", store.resume_password_recovery(**self.owner).state)
        self.assertEqual(1, sum(url.endswith("/password/add") for _, url, _ in session.events))
        recover.assert_not_called()

    def test_explicit_final_403_exhaustion_keeps_rejected_result_without_inventing_unknown(self):
        from http.cookiejar import CookieJar
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.accounts.password_setup import protocol
        from tests.accounts.test_password_setup_protocol import FakeSession, Response, PASSWORD_PAGE

        session = FakeSession(
            [Response({"csrfToken": "fixture-csrf"}), Response(url=PASSWORD_PAGE)],
            [Response({"url": "https://auth.openai.com/oauth/authorize?state=fixture"}), Response(status=403)],
        )
        session.proxy = "http://first.example:8080"
        session.chrome_identity = {"impersonate": "chrome"}
        session.session = SimpleNamespace(cookies=CookieJar(), timeout=20, close=Mock())
        session.protocol_traffic = None
        with patch.object(protocol, "_sentinel_headers", return_value={}):
            result = self.run_service(
                protocol.add_password, reuse=(self.reusable_session()[0], session),
                route_recover=Mock(return_value=None),
            )
        self.assertFalse(result["ok"])
        self.assertEqual("rejected", result["remote_receipt_state"])
        self.assertEqual("started", store.resume_password_recovery(**self.owner).state)
        self.assertEqual("account_action_route_exhausted", result["error_code"])

    def test_reused_session_adds_password_without_login_or_password_verification(self):
        events = []
        reused = self.reusable_session()

        def add(session, email, password, **kwargs):
            self.assertIs(session, reused[1])
            self.assertEqual("fresh-token", account_record_fixtures.snapshot_account(self.account_id)["access_token"])
            self.assertEqual(password, store.resume_password_recovery(**self.owner).password)
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()

        result = self.run_service(add, reuse=reused,
            login=lambda *a, **k: self.fail("已有会话有效时不应重新登录"),
            report=lambda **event: events.append(event))
        self.assertTrue(result["ok"])
        self.assertTrue(result["session_reused"])
        self.assertTrue(result["password_added"])
        self.assertFalse(result["password_verified"])
        self.assertEqual("accepted", account_record_fixtures.snapshot_account(self.account_id)["last_password_auth_status"])
        self.assertIn("已有会话校验通过", next(e["message"] for e in events if e["state"] == "success"))

    def test_reused_session_rejected_before_dispatch_logs_in_and_keeps_same_candidate(self):
        candidates = []

        def add(_session, _email, password, **kwargs):
            candidates.append(password)
            if len(candidates) == 1:
                raise self.service.ProtocolPasswordSetupError("password_setup_session_expired", "已有认证会话已失效")
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()

        result = self.run_service(add, reuse=self.reusable_session())
        self.assertTrue(result["ok"])
        self.assertFalse(result["session_reused"])
        self.assertEqual(2, len(candidates))
        self.assertEqual(candidates[0], candidates[1])

    def test_reused_session_unknown_submission_keeps_candidate_without_second_login(self):
        def add(_session, _email, password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_request_unknown", "密码提交回执未知", True)

        result = self.run_service(add, reuse=self.reusable_session(),
            login=lambda *a, **k: self.fail("提交结果未知时不得在本轮自动重新登录并重复提交"))
        self.assertFalse(result["ok"])
        self.assertTrue(result["session_reused"])
        self.assertTrue(result["mutation_submitted"])
        self.assertEqual("unknown", result["remote_receipt_state"])
        self.assertEqual("unknown", store.resume_password_recovery(**self.owner).state)

    def test_saved_original_password_is_verified_when_no_session_can_be_reused(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42"}),
        })

        def login(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "password_auth_status": "verified", "auth_method": "password",
                "session": matching_session(email)}, object())

        result = self.run_service(lambda *a, **k: self.fail("原密码已验证，不应调用添加密码"),
            login=login)
        self.assertTrue(result["ok"])
        self.assertTrue(result["password_verified"])
        self.assertFalse(result["session_reused"])

    def test_valid_session_takes_priority_over_a_saved_candidate_password(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Unverified-pass-42", "account_password_state": "candidate"}),
        })
        previous = self.prepare()

        def add(_session, _email, password, **kwargs):
            self.assertEqual(previous.password, password)
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()

        result = self.run_service(add, reuse=self.reusable_session(),
            login=lambda *a, **k: self.fail("有效会话不应因本地已有候选密码而重新登录"))
        self.assertTrue(result["ok"])
        self.assertTrue(result["session_reused"])
        self.assertTrue(result["password_added"])
        self.assertFalse(result["password_verified"])
        self.assertEqual(previous.password, self.extra()["account_password"])

    def test_saved_session_token_is_loaded_privately_when_account_read_model_omits_it(self):
        from http.cookiejar import CookieJar
        from types import SimpleNamespace
        from unittest.mock import Mock
        from core.accounts.password_setup import session as session_reuse

        account_record_fixtures.update_account(self.account_id, {
            "chatgpt_session": json.dumps({**matching_session(self.email), "sessionToken": "fixture-saved-session"}),
            "extra_json": json.dumps({"account_password": "Unverified-pass-42", "account_password_state": "candidate"}),
        })
        self.assertNotIn("chatgpt_session", self.service.db.get_account_by_email(self.email))
        client = SimpleNamespace(device_id="fixture-device", browser_profile={
            "screen_width": 1920, "screen_height": 1080, "device_pixel_ratio": 1,
            "hardware_concurrency": 8, "device_memory": 8, "js_heap_size_limit": 4096000000},
            session=SimpleNamespace(cookies=CookieJar(), close=Mock()),
            get_nextauth_headers=lambda **kwargs: {},
            get=Mock(return_value=SimpleNamespace(status_code=200, json=lambda: matching_session(self.email))))

        def add(_session, _email, _password, **kwargs):
            self.assertEqual("fixture-saved-session", next(cookie.value for cookie in client.session.cookies
                if cookie.name == "__Secure-next-auth.session-token"))
            kwargs["on_dispatched"]()
            kwargs["on_confirmed"]()

        with patch.object(session_reuse.protocol_sessions, "load_session", return_value=None), \
                patch.object(session_reuse, "BrowserSession", return_value=client), \
                patch.object(self.service, "refresh_access_token", side_effect=AssertionError("有效会话不得重新登录")), \
                patch.object(self.service, "add_password", side_effect=add):
            result = self.service.run_protocol_password_setup(self.email, proxy="",
                execution_fence={"run_id": self.owner["operation_run_id"],
                    "execution_id": self.owner["operation_execution_id"], "lease_token": self.owner["operation_lease_token"]})
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["session_reused"])
        self.assertTrue(result["password_added"])
        self.assertFalse(result["password_verified"])
        client.get.assert_called_once()
        client.session.close.assert_called_once_with()

    def test_remote_already_set_after_session_reuse_does_not_verify_saved_password(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Unverified-pass-42", "account_password_state": "candidate"}),
        })

        def add(_session, _email, _password, **kwargs):
            kwargs["on_dispatched"]()
            raise self.service.ProtocolPasswordSetupError("password_setup_already_set", "远端账号已设置密码")

        result = self.run_service(add, reuse=self.reusable_session(),
            login=lambda *a, **k: self.fail("远端明确已有密码不应在本轮再次登录"))
        self.assertFalse(result["ok"])
        self.assertEqual("password_setup_already_set", result["error_code"])
        self.assertTrue(result["session_reused"])
        self.assertFalse(result["password_verified"])
        self.assertEqual("Unverified-pass-42", self.extra()["account_password"])
        self.assertEqual("candidate", self.extra()["account_password_state"])
