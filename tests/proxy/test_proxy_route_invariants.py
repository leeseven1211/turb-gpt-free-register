import unittest
import ast
import inspect
import sys
import textwrap
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlparse


class ProxyRouteInvariantTests(unittest.TestCase):
    def test_cloak_registration_requires_pool_proxy_when_default_proxy_disabled(self):
        from core.browser.legacy.cloakbrowser import driver as cloakbrowser_driver

        with patch.object(cloakbrowser_driver._cfg, "CLOAK_USE_PROXY", False):
            with self.assertRaisesRegex(RuntimeError, "必须使用统一代理池"):
                cloakbrowser_driver.build_cloak_driver()

    def test_cloak_registration_keeps_explicit_lease_when_default_proxy_disabled(self):
        from core.browser.legacy.cloakbrowser import driver as cloakbrowser_driver

        browser = MagicMock()
        context = MagicMock()
        browser.new_context.return_value = context
        context.new_page.return_value = MagicMock()
        cloak_module = SimpleNamespace(
            launch=MagicMock(return_value=browser),
            launch_persistent_context=MagicMock(),
        )
        with (
            patch.dict(sys.modules, {"cloakbrowser": cloak_module}),
            patch.object(cloakbrowser_driver._cfg, "CLOAK_USE_PROXY", False),
            patch.object(cloakbrowser_driver, "_build_cloak_locale_options", return_value={}),
        ):
            cloakbrowser_driver.build_cloak_driver(proxy="http://proxy.example:8080")

        self.assertEqual(
            "http://proxy.example:8080",
            cloak_module.launch.call_args.kwargs["proxy"],
        )

    def test_roxy_registration_rejects_proxyless_business_entry(self):
        from core.registration.roxy import run_roxy_registration

        with self.assertRaisesRegex(RuntimeError, "必须使用统一代理池"):
            run_roxy_registration("account@example.com", "Example", "2000-01-01")

    def test_protocol_registration_rejects_proxyless_business_entry(self):
        from core.registration.protocol_oss_2 import run_protocol_oss_2_registration

        for proxy in (None, ""):
            with self.subTest(proxy=proxy), self.assertRaisesRegex(RuntimeError, "必须使用统一代理池"):
                run_protocol_oss_2_registration("account@example.com", "Example", "2000-01-01", proxy=proxy)

    def test_browser_runtime_timeout_does_not_quarantine_proxy(self):
        from core.codex import retry_service as codex_retry_service

        self.assertTrue(codex_retry_service._account_setup_transport_failure(RuntimeError("net::ERR_PROXY_CONNECTION_FAILED")))
        for message in ("page load timeout", "timed out receiving message from renderer", "disconnected: not connected to devtools"):
            with self.subTest(message=message):
                self.assertFalse(codex_retry_service._account_setup_transport_failure(RuntimeError(message)))

    def test_live_check_only_marks_explicit_network_preflight_as_proxy_fault(self):
        from core.accounts.liveness import service as live_check_service

        self.assertTrue(
            live_check_service._is_proxy_transport_failure(
                {"error": "network_preflight_failed", "error_category": "network"}
            )
        )
        self.assertTrue(
            live_check_service._is_proxy_transport_failure(
                {"error": "线路连接失败", "error_code": "network_preflight_failed"}
            )
        )
        self.assertFalse(
            live_check_service._is_proxy_transport_failure(
                {"error": "auth_route_rejected", "error_category": "network"}
            )
        )
        self.assertFalse(
            live_check_service._is_proxy_transport_failure(
                {"error": "TimeoutError: page load timeout"}
            )
        )

    def test_account_action_proxy_acquisition_retries_duplicate_with_new_rotation_index(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(proxy_url="http://second.example:8080")
        acquire = MagicMock(
            side_effect=[
                RuntimeError("1024Proxy 获取失败：DuplicateProxyError: duplicate endpoint"),
                route,
            ]
        )
        retry_callback = MagicMock()

        with (
            patch.object(live_check_service, "_account_action_proxy_retry_limit", return_value=1),
            patch.object(live_check_service, "_account_action_proxy_retry_delay", return_value=0),
            patch.object(live_check_service.time, "sleep"),
        ):
            result = live_check_service._acquire_account_proxy_with_retries(
                acquire_proxy=acquire,
                account_id=612,
                email="account@example.com",
                purpose="token-refresh",
                rotation_index=7,
                retry_callback=retry_callback,
            )

        self.assertIs(route, result)
        self.assertEqual(2, acquire.call_count)
        self.assertEqual(7, acquire.call_args_list[0].kwargs["rotation_index"])
        self.assertEqual(8, acquire.call_args_list[1].kwargs["rotation_index"])
        retry_callback.assert_called_once()

    def test_account_action_proxy_acquisition_does_not_retry_configuration_error(self):
        from core.accounts.liveness import service as live_check_service

        acquire = MagicMock(side_effect=RuntimeError("无法确定账号注册国家"))
        with patch.object(live_check_service, "_account_action_proxy_retry_limit", return_value=2):
            with self.assertRaisesRegex(RuntimeError, "无法确定账号注册国家"):
                live_check_service._acquire_account_proxy_with_retries(
                    acquire_proxy=acquire,
                    account_id=612,
                    email="account@example.com",
                    purpose="token-refresh",
                )
        acquire.assert_called_once()

    def test_blank_auth_shell_error_is_eligible_for_fresh_registration_proxy(self):
        from core.registration.service import _is_transient_registration_proxy_error

        self.assertTrue(
            _is_transient_registration_proxy_error(
                "找不到邮箱输入框/邮箱入口，state={'actions': [], 'inputs': [], "
                "'url': 'https://chatgpt.com/auth/login'}"
            )
        )
        self.assertTrue(
            _is_transient_registration_proxy_error(
                '找不到邮箱输入框/邮箱入口，state={"actions": [], "inputs": [], '
                '"url": "https://chatgpt.com/auth/login"}'
            )
        )

    @staticmethod
    def _codex_call_keywords(func) -> dict[str, ast.AST]:
        tree = ast.parse(textwrap.dedent(inspect.getsource(func)))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.id if isinstance(node.func, ast.Name) else getattr(node.func, "attr", "")
            if name == "run_roxy_codex_oauth":
                return {item.arg: item.value for item in node.keywords if item.arg}
        raise AssertionError("run_roxy_codex_oauth call not found")

    def test_browser_session_fails_closed_in_platform_mode_without_lease(self):
        from core.auth.protocol.session import BrowserSession

        with patch("core.proxy.provider.registration_proxy_mode", return_value="1024"):
            with self.assertRaisesRegex(RuntimeError, "禁止.*PROXY_POOL"):
                BrowserSession(proxy=None)

    def test_browser_session_uses_stable_identity_only_when_explicitly_passed(self):
        from core.auth.protocol.session import BrowserSession
        from core.storage.accounts.auth import _derive_identity

        identity = _derive_identity("55" * 32)
        with patch("core.auth.protocol.session.Session"):
            session = BrowserSession(proxy="", detect_exit_geo=False, identity=identity)

        self.assertEqual(identity["device_id"], session.device_id)
        self.assertEqual(identity["profile_ref"], session.protocol_profile_ref)
        self.assertEqual(identity["profile_version"], session.protocol_profile_version)
        self.assertEqual(identity["browser_profile"]["screen_width"], session.browser_profile["screen_width"])
        self.assertEqual(identity["browser_profile"]["hardware_concurrency"], session.browser_profile["hardware_concurrency"])

        with patch("core.auth.protocol.session.Session"):
            second = BrowserSession(proxy="", detect_exit_geo=False, identity=identity)
        self.assertEqual(session.device_id, second.device_id)
        self.assertNotEqual(session.oai_session_id, second.oai_session_id)
        self.assertNotEqual(session.sentinel_sid, second.sentinel_sid)

    def test_codex_standalone_call_acquires_platform_account_route(self):
        from core.codex import oauth as codex_oauth

        route = SimpleNamespace(
            proxy_url="http://platform.example:8080",
            provider="1024proxy",
            region="JP",
            public_dict=lambda: {"network_route": "proxy"},
            release=MagicMock(),
        )
        expected = {"ok": True, "status": "success"}
        with (
            patch("config.codex.CODEX_OAUTH_DRIVER", "same_as_registration"),
            patch("config.roxybrowser.REGISTRATION_DRIVER", "roxy"),
            patch("core.db.get_account_by_email", return_value={"id": 7}),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as acquire,
            patch("core.codex.roxy.oauth.run_roxy_codex_oauth", return_value=expected) as run_roxy,
        ):
            result = codex_oauth.run_codex_oauth("account@example.com", force=True)

        self.assertEqual(expected, result)
        acquire.assert_called_once_with(
            account_id=7,
            email="account@example.com",
            purpose="codex-oauth",
        )
        run_roxy.assert_called_once()
        self.assertEqual("http://platform.example:8080", run_roxy.call_args.kwargs["proxy"])
        route.release.assert_called_once()

    def test_authorize_url_can_preserve_existing_login_session(self):
        from core.codex.oauth import _build_authorize_url

        params = parse_qs(urlparse(_build_authorize_url("state", "challenge", prompt=None)).query)
        self.assertNotIn("prompt", params)

        login_params = parse_qs(urlparse(_build_authorize_url("state", "challenge")).query)
        self.assertEqual(["login"], login_params.get("prompt"))

    def test_live_check_explicit_direct_does_not_fall_back_to_pool(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = MagicMock()
        with (
            patch("core.accounts.liveness.protocol.legacy.BrowserSession", return_value=session) as browser_session,
            patch("core.accounts.liveness.protocol.legacy._warm_protocol_login_context") as warm_context,
            patch("core.accounts.liveness.protocol.legacy.get_csrf_token", return_value="csrf"),
            patch("core.accounts.liveness.protocol.legacy.signin_openai", return_value="https://auth.example/authorize"),
            patch("core.accounts.liveness.protocol.legacy.human_delay"),
        ):
            returned, url = account_liveness._network_preflight_with_retry(
                "account@example.com",
                "",
                max_attempts=1,
            )

        self.assertIs(session, returned)
        self.assertEqual("https://auth.example/authorize", url)
        browser_session.assert_called_once_with(proxy="")
        warm_context.assert_called_once_with(session)

    def test_live_check_warms_browser_like_context_before_csrf(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = MagicMock()
        with (
            patch("core.accounts.liveness.protocol.legacy.network_preflight") as network_preflight,
            patch("core.auth.protocol.chatgpt_bootstrap.anonymous_bootstrap") as anonymous_bootstrap,
            patch("core.accounts.liveness.protocol.legacy.human_delay") as human_delay,
            patch.object(account_liveness._protocol_cfg, "CHATGPT_ANON_BOOTSTRAP_ENABLED", True),
            patch.object(account_liveness._protocol_cfg, "CHATGPT_BOOTSTRAP_STRICT", False),
        ):
            account_liveness._warm_protocol_login_context(session)

        network_preflight.assert_called_once_with(session)
        anonymous_bootstrap.assert_called_once_with(session, strict=False)
        self.assertEqual(
            [unittest.mock.call("navigate"), unittest.mock.call("navigate")],
            human_delay.call_args_list,
        )

    def test_live_check_preflight_uses_fresh_proxy_from_supplier(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        first_session = MagicMock(proxy="http://first.example:8080", device_id="first-device")
        second_session = MagicMock(proxy="http://second.example:8080", device_id="second-device")
        supplier = MagicMock(side_effect=["http://first.example:8080", "http://second.example:8080"])
        with (
            patch("core.accounts.liveness.protocol.legacy.BrowserSession", side_effect=[first_session, second_session]) as browser_session,
            patch("core.accounts.liveness.protocol.legacy._warm_protocol_login_context"),
            patch("core.accounts.liveness.protocol.legacy.get_csrf_token", side_effect=[RuntimeError("HTTP 403"), "csrf"]),
            patch("core.accounts.liveness.protocol.legacy.signin_openai", return_value="https://auth.example/authorize"),
            patch("core.accounts.liveness.protocol.legacy.human_delay"),
            patch("core.accounts.liveness.protocol.legacy.time.sleep"),
        ):
            returned, url = account_liveness._network_preflight_with_retry(
                "account@example.com",
                None,
                max_attempts=2,
                proxy_supplier=supplier,
            )

        self.assertIs(second_session, returned)
        self.assertEqual("https://auth.example/authorize", url)
        self.assertEqual([unittest.mock.call(1), unittest.mock.call(2)], supplier.call_args_list)
        self.assertEqual(
            [
                unittest.mock.call(proxy="http://first.example:8080"),
                unittest.mock.call(proxy="http://second.example:8080"),
            ],
            browser_session.call_args_list,
        )
        first_session.session.close.assert_called_once()

    def test_live_check_preflight_does_not_repeat_same_direct_route(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = MagicMock(proxy="")
        supplier = MagicMock(return_value="")
        with (
            patch("core.accounts.liveness.protocol.legacy.BrowserSession", return_value=session) as browser_session,
            patch("core.accounts.liveness.protocol.legacy._warm_protocol_login_context", side_effect=RuntimeError("HTTP 403")),
            patch("core.accounts.liveness.protocol.legacy.time.sleep"),
        ):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                account_liveness._network_preflight_with_retry(
                    "account@example.com",
                    None,
                    proxy_supplier=supplier,
                )

        supplier.assert_called_once_with(1)
        browser_session.assert_called_once_with(proxy="")

    def test_protocol_preflight_records_rotation_without_reusing_session_ids(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        first_session = MagicMock(proxy="http://first.example:8080", device_id="first-device")
        second_session = MagicMock(proxy="http://second.example:8080", device_id="second-device")
        recorder = MagicMock()
        supplier = MagicMock(side_effect=["http://first.example:8080", "http://second.example:8080"])
        with (
            patch("core.accounts.liveness.protocol.legacy.BrowserSession", side_effect=[first_session, second_session]),
            patch("core.accounts.liveness.protocol.legacy._warm_protocol_login_context"),
            patch("core.accounts.liveness.protocol.legacy.get_csrf_token", side_effect=[RuntimeError("HTTP 403"), "csrf"]),
            patch("core.accounts.liveness.protocol.legacy.signin_openai", return_value="https://auth.example/authorize"),
            patch("core.accounts.liveness.protocol.legacy.human_delay"),
            patch("core.accounts.liveness.protocol.legacy.time.sleep"),
        ):
            returned, _ = account_liveness._network_preflight_with_retry(
                "account@example.com",
                None,
                max_attempts=2,
                proxy_supplier=supplier,
                context_recorder=recorder,
            )

        self.assertIs(second_session, returned)
        self.assertEqual(2, recorder.open_protocol_session.call_count)
        recorder.finish_session.assert_called_once_with(
            first_session,
            status="rotated",
            result_code="network_preflight_retry",
        )

    def test_live_check_without_saved_token_does_not_login_or_acquire_route(self):
        from core.accounts.liveness import service as live_check_service

        def make_route(proxy_url: str):
            return SimpleNamespace(
                proxy_url=proxy_url,
                public_dict=lambda: {
                    "proxy_mode": "1024",
                    "network_route": "proxy",
                    "proxy_provider": "1024proxy",
                    "proxy_used": proxy_url,
                    "proxy_region": "US",
                },
                release=MagicMock(),
            )

        first_route = make_route("http://first.example:8080")
        second_route = make_route("http://second.example:8080")

        with (
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={}),
            patch.object(live_check_service.db, "update_account_liveness") as updated,
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "check_account_liveness") as email_login,
            patch("core.proxy.account_routes.acquire_account_proxy", side_effect=[first_route, second_route]) as acquire,
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
        ):
            result = live_check_service._run_live_check(
                account_id=8,
                email="account@example.com",
                proxy=None,
                trigger="manual",
            )

        self.assertFalse(result["ok"])
        self.assertIn("没有 accessToken", result["error"])
        acquire.assert_not_called()
        email_login.assert_not_called()
        self.assertNotIn("access_token", updated.call_args.args[1])

    def test_protocol_v2_refresh_loads_stable_identity_only_in_account_stable_mode(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://stable.example:8080",
            public_dict=lambda: {
                "proxy_mode": "explicit",
                "network_route": "proxy",
                "proxy_provider": "manual",
                "proxy_used": "http://stable.example:8080",
                "proxy_region": "US",
            },
            release=MagicMock(),
        )
        identity = SimpleNamespace(profile_ref="abc123def456", profile_version=1)
        refreshed = {
            "ok": True,
            "status": "live",
            "access_token": "fresh-token",
            "session": {"account": {"planType": "free"}},
            "validation_method": "authenticated_session",
            "live_check_driver": "protocol_v2",
        }
        with (
            patch("config.account.ACCOUNT_AUTH_V2_ENABLED", True),
            patch("config.account.ACCOUNT_AUTH_PROFILE_MODE", "account_stable"),
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "expired-token"}),
            patch.object(live_check_service.db, "update_account_liveness"),
            patch.object(live_check_service, "token_claims", return_value={"token_expired": True}),
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as acquire,
            patch("core.storage.accounts.auth.ensure_account_protocol_identity", return_value=identity) as ensure,
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value=refreshed) as refresh,
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy="",
                trigger="token_refresh_manual",
                force_refresh=True,
                refresh_driver="protocol_v2",
            )

        self.assertTrue(result["ok"])
        ensure.assert_called_once_with(85)
        self.assertIs(identity, refresh.call_args.kwargs["identity"])
        self.assertNotIn("explicit_proxy", acquire.call_args.kwargs)
        route.release.assert_called_once_with(reason="live-check-85")

    def test_live_check_uses_valid_saved_token_before_email_login(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://fresh.example:8080",
            public_dict=lambda: {
                "proxy_mode": "1024",
                "network_route": "proxy",
                "proxy_provider": "1024proxy",
                "proxy_used": "http://fresh.example:8080",
                "proxy_region": "US",
            },
            release=MagicMock(),
        )
        updated = MagicMock()
        with (
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "valid-token"}),
            patch.object(live_check_service.db, "update_account_liveness", updated),
            patch.object(live_check_service, "token_claims", return_value={"token_expired": False}),
            patch.object(
                live_check_service,
                "check_account_plan",
                return_value={"ok": True, "http_status": 200, "current_plan_type": "free"},
            ) as probe,
            patch.object(live_check_service, "check_account_liveness") as email_login,
            patch.object(live_check_service, "_append_log"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy=None,
                trigger="manual",
            )

        self.assertTrue(result["ok"])
        self.assertEqual("live", result["status"])
        self.assertEqual("access_token", result["validation_method"])
        probe.assert_called_once_with(
            "valid-token",
            proxy="http://fresh.example:8080",
            max_attempts=1,
        )
        email_login.assert_not_called()
        persisted = updated.call_args.args[1]
        self.assertTrue(persisted["ok"])
        self.assertEqual("access_token", persisted["validation_method"])
        route.release.assert_called_once_with(reason="live-check-85")

    def test_expired_token_live_check_does_not_login_or_refresh(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://fresh.example:8080",
            public_dict=lambda: {
                "proxy_mode": "1024",
                "network_route": "proxy",
                "proxy_provider": "1024proxy",
                "proxy_used": "http://fresh.example:8080",
                "proxy_region": "US",
            },
            release=MagicMock(),
        )
        with (
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "expired-token"}),
            patch.object(live_check_service.db, "update_account_liveness") as updated,
            patch.object(live_check_service, "token_claims", return_value={"token_expired": True}),
            patch.object(
                live_check_service,
                "check_account_plan",
                return_value={"ok": False, "token_expired": True, "http_status": 401, "error": "AT expired"},
            ) as probe,
            patch.object(live_check_service, "check_account_liveness") as email_login,
            patch.object(live_check_service, "_append_log"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy="http://fresh.example:8080",
                trigger="manual",
            )

        self.assertFalse(result["ok"])
        self.assertEqual("failed", result["status"])
        self.assertEqual(401, result["http_status"])
        self.assertIn("刷新AT", result["error"])
        probe.assert_called_once_with(
            "expired-token",
            proxy="http://fresh.example:8080",
            max_attempts=1,
        )
        email_login.assert_not_called()
        self.assertNotIn("access_token", updated.call_args.args[1])
        self.assertEqual(401, updated.call_args.args[1]["http_status"])

    def test_ordinary_live_check_records_optional_context_without_auth_refresh(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://fresh.example:8080",
            public_dict=lambda: {
                "proxy_mode": "1024",
                "network_route": "proxy",
                "proxy_provider": "1024proxy",
                "proxy_used": "http://fresh.example:8080",
                "proxy_region": "US",
            },
            release=MagicMock(),
        )
        with (
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "valid-token"}),
            patch.object(live_check_service.db, "update_account_liveness"),
            patch.object(live_check_service, "token_claims", return_value={"token_expired": False}),
            patch.object(
                live_check_service,
                "check_account_plan",
                return_value={"ok": True, "http_status": 200, "current_plan_type": "free"},
            ) as plan_check,
            patch.object(live_check_service, "check_account_liveness") as email_login,
            patch("core.storage.accounts.auth.ensure_account_protocol_identity") as ensure_identity,
            patch("core.storage.accounts.auth.AuthContextRecorder.from_account_action_task") as recorder,
            patch.object(live_check_service, "_append_log"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
            patch("config.account.ACCOUNT_AUTH_PROFILE_MODE", "account_stable"),
            patch("config.account.ACCOUNT_AUTH_RAW_CONTEXT_ENABLED", True),
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy=None,
                trigger="manual",
            )

        self.assertTrue(result["ok"])
        self.assertEqual("access_token", result["validation_method"])
        ensure_identity.assert_not_called()
        recorder.assert_called_once_with(
            None,
            account_id=85,
            protocol_identity=None,
            action="live_check",
            driver="protocol_current",
        )
        self.assertIs(
            plan_check.call_args.kwargs["context_recorder"],
            recorder.return_value,
        )
        email_login.assert_not_called()

    def test_force_refresh_uses_roxy_after_protocol_login_failure(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://fixture-roxy-route.example:8080",
            public_dict=lambda: {"network_route": "proxy", "proxy_provider": "manual", "proxy_region": "JP"},
            release=MagicMock(),
        )
        refreshed = {
            "ok": True,
            "status": "live",
            "access_token": "fresh-token",
            "session": {"account": {"planType": "free"}},
            "validation_method": "roxy_email_otp",
        }
        with (
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "expired-token"}),
            patch.object(live_check_service.db, "update_account_liveness") as updated,
            patch.object(live_check_service, "token_claims", return_value={"token_expired": True}),
            patch.object(
                live_check_service,
                "check_account_liveness",
                return_value={"ok": False, "status": "failed", "error": "HTTP 403"},
            ),
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as acquire,
            patch("core.accounts.liveness.roxy.flow.available", return_value=True),
            patch("core.accounts.liveness.roxy.flow.refresh_access_token", return_value=refreshed) as roxy_refresh,
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy=None,
                trigger="token_refresh_manual",
                force_refresh=True,
            )

        self.assertTrue(result["ok"])
        self.assertEqual("roxy_email_otp", result["validation_method"])
        self.assertTrue(result["fallback_used"])
        self.assertEqual("roxy_browser", result["auth_method"])
        self.assertEqual("browser_roxy", result["live_check_driver"])
        roxy_refresh.assert_called_once_with("first@example.com", proxy=route.proxy_url)
        acquire.assert_called_once()
        route.release.assert_called_once_with(reason="live-check-85")
        self.assertEqual("fresh-token", updated.call_args.args[1]["access_token"])

    def test_roxy_fallback_rotates_automatic_route_after_protocol_failure(self):
        from core.accounts.liveness import service as live_check_service

        def make_route(proxy_url: str):
            return SimpleNamespace(
                proxy_url=proxy_url,
                public_dict=lambda: {
                    "proxy_mode": "1024",
                    "network_route": "proxy",
                    "proxy_provider": "1024proxy",
                    "proxy_used": proxy_url,
                    "proxy_region": "JP",
                },
                release=MagicMock(),
            )

        first_route = make_route("http://first.example:8080")
        second_route = make_route("http://second.example:8080")
        protocol_failed = {
            "ok": False,
            "status": "failed",
            "error": "protocol_network_error",
            "roxy_fallback_allowed": True,
            "live_check_driver": "protocol_v2",
        }
        roxy_result = {
            "ok": False,
            "status": "failed",
            "error": "Roxy RuntimeError: ERR_SSL_PROTOCOL_ERROR",
            "validation_method": "roxy_email_otp",
        }

        def run_protocol(*_args, **kwargs):
            kwargs["proxy_supplier"](1)
            return protocol_failed

        with (
            patch("config.account.ACCOUNT_AUTH_V2_ENABLED", True),
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "expired-token"}),
            patch.object(live_check_service.db, "update_account_liveness") as updated,
            patch.object(live_check_service, "token_claims", return_value={"token_expired": True}),
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
            patch("core.proxy.account_routes.acquire_account_proxy", side_effect=[first_route, second_route]) as acquire,
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", side_effect=run_protocol),
            patch("core.accounts.liveness.roxy.flow.available", return_value=True),
            patch("core.accounts.liveness.roxy.flow.refresh_access_token", return_value=roxy_result) as roxy_refresh,
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy=None,
                trigger="token_refresh_manual",
                force_refresh=True,
                refresh_driver="protocol_v2",
            )

        self.assertFalse(result["ok"])
        self.assertEqual(2, acquire.call_count)
        first_route.release.assert_called_once_with(reason="live-check-85-roxy-fallback-rotate")
        roxy_refresh.assert_called_once_with("first@example.com", proxy=second_route.proxy_url)
        self.assertTrue(updated.call_args.args[1]["fallback_used"])
        second_route.release.assert_called_once_with(reason="live-check-85")

    def test_roxy_liveness_reuses_saved_password_on_login_password_page(self):
        from core.accounts.liveness.roxy import flow as roxy_liveness

        driver = MagicMock(current_url="https://auth.openai.com/log-in/password")
        with (
            patch.object(roxy_liveness, "_page_account_unusable_code", return_value=""),
            patch.object(roxy_liveness, "_type_email_address"),
            patch.object(roxy_liveness, "_submit_email_step"),
            patch.object(roxy_liveness, "_wait_email_submit_next_state", return_value="login_password"),
            patch.object(roxy_liveness, "_is_login_password_page", return_value=True),
            patch.object(roxy_liveness, "_is_email_verification_page", return_value=False),
            patch.object(roxy_liveness, "_has_access_token", return_value=False),
            patch("core.codex.roxy.oauth.complete_openai_login_challenge", return_value="advanced") as challenge,
        ):
            result = roxy_liveness._enter_existing_account_otp(
                driver,
                "account@example.com",
                password="saved-password",
                totp_secret="saved-totp",
            )

        self.assertEqual("logged_in", result)
        challenge.assert_called_once_with(
            driver,
            "account@example.com",
            "saved-password",
            "saved-totp",
            timeout=45,
            page_classifier=roxy_liveness._classify_at_login_page,
        )

    def test_force_refresh_rejects_account_without_existing_access_token(self):
        from core.accounts.liveness import service as live_check_service

        with (
            patch.object(
                live_check_service.db,
                "get_account",
                return_value={"id": 8, "email": "pending@example.com", "access_token": ""},
            ),
            patch.object(live_check_service.db, "account_is_deactivated", return_value=False),
            patch.object(live_check_service._QUEUE_SLOTS, "acquire") as acquire_slot,
            patch.object(live_check_service.db, "claim_account_live_check", return_value=True) as claim,
            patch.object(live_check_service.account_task_store, "create_task", return_value=999),
            patch.object(live_check_service._EXECUTOR, "submit"),
        ):
            result = live_check_service.enqueue_account_live_check(
                account_id=8,
                email="pending@example.com",
                trigger="token_refresh_manual",
                force_refresh=True,
            )

        self.assertFalse(result["accepted"])
        self.assertIn("没有现有 access_token", result["error"])
        acquire_slot.assert_not_called()
        claim.assert_not_called()

    def test_force_refresh_classifies_manual_import_without_existing_access_token(self):
        from core.accounts.liveness import service as live_check_service

        with (
            patch.object(
                live_check_service.db,
                "get_account",
                return_value={
                    "id": 8,
                    "email": "imported@example.com",
                    "email_source": "manual_import",
                    "access_token": "",
                },
            ),
            patch.object(live_check_service.db, "account_is_deactivated", return_value=False),
            patch.object(live_check_service, "deployment_unavailable", return_value=None),
            patch.object(live_check_service._QUEUE_SLOTS, "acquire") as acquire_slot,
            patch.object(live_check_service.db, "claim_account_live_check", return_value=True) as claim,
            patch.object(live_check_service.account_task_store, "create_task", return_value=999),
            patch.object(live_check_service._EXECUTOR, "submit"),
        ):
            result = live_check_service.enqueue_account_live_check(
                account_id=8,
                email="imported@example.com",
                trigger="token_refresh_manual",
                force_refresh=True,
            )

        self.assertFalse(result["accepted"])
        self.assertEqual(result["error_code"], "imported_account_missing_access_token")
        self.assertEqual(result["error"], "此账号尚无访问令牌（AT），当前无法在 Turb 刷新。")
        self.assertNotIn("not_registered", result)
        acquire_slot.assert_not_called()
        claim.assert_not_called()

    def test_protocol_v2_password_rejection_never_enters_roxy_fallback(self):
        from core.accounts.liveness import service as live_check_service

        route = SimpleNamespace(
            proxy_url="http://fresh.example:8080",
            public_dict=lambda: {
                "proxy_mode": "1024",
                "network_route": "proxy",
                "proxy_provider": "1024proxy",
                "proxy_used": "http://fresh.example:8080",
                "proxy_region": "US",
            },
            release=MagicMock(),
        )
        rejected = {
            "ok": False,
            "status": "failed",
            "error": "password_rejected",
            "error_category": "auth",
            "password_auth_status": "rejected",
            "roxy_fallback_allowed": False,
            "live_check_driver": "protocol_v2",
        }
        with (
            patch("config.account.ACCOUNT_AUTH_V2_ENABLED", True),
            patch.object(live_check_service.db, "mark_account_live_check_running", return_value=True),
            patch.object(live_check_service.db, "get_account", return_value={"access_token": "expired-token"}),
            patch.object(live_check_service.db, "update_account_liveness") as updated,
            patch.object(live_check_service, "token_claims", return_value={"token_expired": True}),
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service._QUEUE_SLOTS, "release"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch("core.accounts.liveness.protocol.v2.refresh_access_token", return_value=rejected),
            patch("core.accounts.liveness.roxy.flow.available", return_value=True),
            patch("core.accounts.liveness.roxy.flow.refresh_access_token") as roxy_refresh,
        ):
            result = live_check_service._run_live_check(
                account_id=85,
                email="first@example.com",
                proxy="",
                trigger="token_refresh_manual",
                force_refresh=True,
                refresh_driver="protocol_v2",
            )

        self.assertFalse(result["ok"])
        self.assertEqual("password_rejected", result["error"])
        self.assertEqual("protocol_v2", result["token_refresh_driver"])
        roxy_refresh.assert_not_called()
        self.assertNotIn("access_token", updated.call_args.args[1])
        route.release.assert_called_once_with(reason="live-check-85")

    def test_immediate_browser_oauth_reuses_proxy_and_login_state(self):
        from core.roxy_registration import run_roxy_registration

        for func in (run_roxy_registration,):
            keywords = self._codex_call_keywords(func)
            self.assertEqual("proxy", ast.unparse(keywords["proxy"]))
            self.assertIsInstance(keywords["clear_existing_state"], ast.Constant)
            self.assertIs(False, keywords["clear_existing_state"].value)

    def test_existing_login_account_chooser_matches_only_target_email(self):
        from core.codex.roxy.oauth import _select_existing_account_if_present

        driver = MagicMock()
        driver.execute_script.return_value = {"clicked": True, "actionCount": 3}
        self.assertTrue(_select_existing_account_if_present(driver, "account@example.com"))
        self.assertEqual("account@example.com", driver.execute_script.call_args.args[-1])

        driver.reset_mock()
        self.assertFalse(_select_existing_account_if_present(driver, ""))
        driver.execute_script.assert_not_called()


if __name__ == "__main__":
    unittest.main()
