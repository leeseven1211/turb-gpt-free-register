"""上传专用认证回调只返回网页刷新结果，独立处理 Platform 凭据。"""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.integrations.c2a import platform_oauth, upload_credentials
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost


class C2AUploadCredentialsTests(unittest.TestCase):
    def setUp(self):
        self.context = SimpleNamespace(account_id=17, email="upload@example.test", checkpoint=Mock(), report=Mock())
        self.web_result = {
            "ok": True, "access_token": "fixture-web-at", "proxy_used": "",
            "session": {
                "user": {"id": "fixture-user", "email": "upload@example.test"},
                "account": {"id": "fixture-workspace"},
            },
        }
        self.session = object()
        self.pair = platform_oauth.PlatformCredentials("fixture-platform-at", "fixture-platform-rt", expires_at=1900000000)

    def inline(self, **kwargs):
        result = kwargs["on_authenticated"](self.web_result, self.session)
        self.assertIs(self.web_result, result)
        return {"accepted": True, "result": result}

    def test_web_refresh_success_survives_platform_authorization_failure(self):
        error = platform_oauth.PlatformOAuthError("c2a_platform_auth_required", "Platform 会话需要重新认证")
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline), patch.object(
            platform_oauth, "obtain_platform_credentials", side_effect=error,
        ):
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertIs(error, failure.exception)
        self.assertTrue(self.web_result["ok"])
        self.assertEqual("fixture-web-at", self.web_result["access_token"])
        self.assertNotIn("error_code", self.web_result)

    def test_obtains_a_pair_with_the_authenticated_session_identity(self):
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline) as inline, patch.object(
            platform_oauth, "obtain_platform_credentials", return_value=self.pair,
        ) as obtain:
            pair = upload_credentials.prepare_upload_credentials(self.context)
        self.assertIs(self.pair, pair)
        self.assertEqual((self.session, "upload@example.test"), obtain.call_args.args)
        self.assertEqual("fixture-user", obtain.call_args.kwargs["target_user_id"])
        self.assertEqual("fixture-workspace", obtain.call_args.kwargs["target_workspace_id"])
        self.assertEqual("c2a_platform_upload", inline.call_args.kwargs["trigger"])
        self.assertTrue(inline.call_args.kwargs["force_refresh"])
        self.assertEqual("c2a_authenticate", inline.call_args.kwargs["parent_step_id"])
        nested_context = inline.call_args.kwargs["operation_context"]
        self.assertIs(self.context.report, nested_context.report)
        self.assertIs(self.context.checkpoint, nested_context.checkpoint)
        self.assertEqual(17, nested_context.account_id)
        self.assertNotIn("fixture-platform-", repr(self.context.report.call_args_list))
        self.assertNotIn("fixture-platform-", repr(pair))

    def test_restores_rust_session_from_the_existing_private_cache_with_the_same_proxy(self):
        self.session = None
        cached = {"device_id": "fixture-device", "browser_profile": {"user_agent": "fixture-browser"}, "cookies": [{"name": "fixture-cookie"}]}
        restored = SimpleNamespace(session=SimpleNamespace(close=Mock()))
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline), patch.object(
            upload_credentials.protocol_sessions, "load_session", return_value=cached,
        ), patch.object(upload_credentials, "BrowserSession", return_value=restored) as build, patch.object(
            upload_credentials, "_restore_cookies",
        ) as restore, patch.object(platform_oauth, "obtain_platform_credentials", return_value=self.pair) as obtain:
            self.assertIs(self.pair, upload_credentials.prepare_upload_credentials(self.context))
        self.assertEqual("", build.call_args.kwargs["proxy"])
        self.assertEqual("fixture-device", build.call_args.kwargs["identity"]["device_id"])
        restore.assert_called_once_with(restored, cached)
        self.assertIs(restored, obtain.call_args.args[0])
        restored.session.close.assert_called_once()

    def test_missing_rust_session_fails_before_platform_request(self):
        self.session = None
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline), patch.object(
            upload_credentials.protocol_sessions, "load_session", return_value=None,
        ), patch.object(platform_oauth, "obtain_platform_credentials") as obtain:
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertEqual("c2a_platform_session_unavailable", failure.exception.code)
        obtain.assert_not_called()
        self.assertTrue(self.web_result["ok"])

    def test_cancel_and_lease_lost_are_propagated_after_the_web_result_returns(self):
        for error in (OperationCancelled("测试取消"), OperationLeaseLost("测试租约失效")):
            with self.subTest(error=type(error).__name__), patch.object(
                upload_credentials, "run_account_live_check_inline", side_effect=self.inline,
            ), patch.object(platform_oauth, "obtain_platform_credentials", side_effect=error):
                with self.assertRaises(type(error)) as failure:
                    upload_credentials.prepare_upload_credentials(self.context)
                self.assertIs(error, failure.exception)
        self.assertTrue(self.web_result["ok"])

    def test_failed_web_authentication_never_calls_platform(self):
        with patch.object(upload_credentials, "run_account_live_check_inline", return_value={
            "accepted": True, "result": {"ok": False, "error_code": "password_incorrect"},
        }), patch.object(platform_oauth, "obtain_platform_credentials") as obtain:
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertEqual("c2a_authenticate_failed", failure.exception.code)
        self.assertEqual("c2a_authenticate", failure.exception.stage)
        obtain.assert_not_called()

    def test_failed_web_authentication_retains_a_registered_specific_cause(self):
        with patch.object(upload_credentials, "run_account_live_check_inline", return_value={
            "accepted": True, "result": {"ok": False, "error_code": "password_verify_failed"},
        }), patch.object(platform_oauth, "obtain_platform_credentials") as obtain:
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertEqual("password_verify_failed", failure.exception.code)
        self.assertEqual("password_verify_failed", failure.exception.upstream_cause_code)
        self.assertEqual("c2a_authenticate", failure.exception.stage)
        obtain.assert_not_called()

    def test_cached_session_login_required_runs_one_fresh_login_after_web_writeback(self):
        for driver, cache_fact in (("protocol", {"auth_method": "session_cookie"}), ("protocol_v3", {"session_reused": True}), ("rust", {"session_reused": True})):
            with self.subTest(driver=driver):
                first = {**self.web_result, "live_check_driver": driver, **cache_fact}
                second = {**self.web_result, "live_check_driver": driver, "session_reused": False, "auth_method": "password"}
                completed = []
                contexts = []
                def authenticate(**kwargs):
                    round_index = len(completed)
                    result = (first, second)[round_index]
                    contexts.append(kwargs["operation_context"])
                    self.assertIs(result, kwargs["on_authenticated"](result, self.session))
                    completed.append(result["access_token"])
                    return {"accepted": True, "result": result}
                login_required = platform_oauth.PlatformOAuthError("c2a_platform_login_required", "Platform 会话需要重新认证")
                with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=authenticate) as inline, patch.object(
                    platform_oauth, "obtain_platform_credentials", side_effect=[login_required, self.pair],
                ):
                    self.assertIs(self.pair, upload_credentials.prepare_upload_credentials(self.context))
                self.assertEqual(2, len(completed))
                self.assertEqual(2, inline.call_count)
                self.assertNotIn("reuse_session", inline.call_args_list[0].kwargs)
                self.assertNotIn("driver", inline.call_args_list[0].kwargs)
                self.assertIs(False, inline.call_args_list[1].kwargs["reuse_session"])
                self.assertEqual("protocol" if driver == "protocol_v3" else driver, inline.call_args_list[1].kwargs["driver"])
                self.assertIsNot(contexts[0], contexts[1])
                self.assertTrue(first["ok"])

    def test_fresh_login_is_bounded_to_one_attempt(self):
        self.web_result.update(live_check_driver="protocol", session_reused=True)
        error = platform_oauth.PlatformOAuthError("c2a_platform_login_required", "Platform 会话需要重新认证")
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline) as inline, patch.object(
            platform_oauth, "obtain_platform_credentials", side_effect=error,
        ):
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertIs(error, failure.exception)
        self.assertEqual(2, inline.call_count)

    def test_non_cached_drivers_and_other_platform_errors_never_start_a_fresh_login(self):
        cases = (
            ({"live_check_driver": "protocol", "session_reused": False, "auth_method": "password"}, "c2a_platform_login_required"),
            ({"live_check_driver": "protocol_v2", "session_reused": True}, "c2a_platform_login_required"),
            ({"live_check_driver": "protocol", "auth_method": "session_cookie_password"}, "c2a_platform_login_required"),
            ({"live_check_driver": "rust", "session_reused": True}, "c2a_platform_forbidden"),
            ({"live_check_driver": "protocol", "session_reused": True}, "c2a_platform_unauthorized"),
            ({"live_check_driver": "browser_roxy", "session_reused": True}, "c2a_platform_login_required"),
        )
        for metadata, code in cases:
            with self.subTest(metadata=metadata, code=code):
                self.web_result = {**self.web_result, "session_reused": False, "auth_method": "", **metadata}
                error = platform_oauth.PlatformOAuthError(code, "Platform 授权未完成")
                with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline) as inline, patch.object(
                    platform_oauth, "obtain_platform_credentials", side_effect=error,
                ):
                    with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                        upload_credentials.prepare_upload_credentials(self.context)
                self.assertIs(error, failure.exception)
                self.assertEqual(1, inline.call_count)

    def test_second_round_authentication_failure_discards_the_first_platform_error(self):
        self.web_result.update(live_check_driver="protocol", session_reused=True)
        error = platform_oauth.PlatformOAuthError("c2a_platform_login_required", "Platform 会话需要重新认证")
        def authenticate(**kwargs):
            if kwargs.get("reuse_session") is False:
                return {"accepted": True, "result": {"ok": False, "error_code": "password_verify_failed"}}
            return self.inline(**kwargs)
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=authenticate) as inline, patch.object(
            platform_oauth, "obtain_platform_credentials", side_effect=error,
        ) as obtain:
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertEqual("password_verify_failed", failure.exception.code)
        self.assertEqual("c2a_authenticate", failure.exception.stage)
        self.assertEqual(2, inline.call_count)
        self.assertEqual(1, obtain.call_count)

    def test_second_round_cancellation_is_propagated_without_another_login(self):
        self.web_result.update(live_check_driver="rust", session_reused=True)
        error = platform_oauth.PlatformOAuthError("c2a_platform_login_required", "Platform 会话需要重新认证")
        cancelled = OperationCancelled("第二次认证取消")
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=self.inline) as inline, patch.object(
            platform_oauth, "obtain_platform_credentials", side_effect=[error, cancelled],
        ):
            with self.assertRaises(OperationCancelled) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertIs(cancelled, failure.exception)
        self.assertEqual(2, inline.call_count)

    def test_failed_web_writeback_never_triggers_a_fresh_login(self):
        self.web_result.update(live_check_driver="protocol", session_reused=True)
        error = platform_oauth.PlatformOAuthError("c2a_platform_login_required", "Platform 会话需要重新认证")
        def authenticate(**kwargs):
            self.inline(**kwargs)
            return {"accepted": True, "result": {**self.web_result, "ok": False, "error_code": "refresh_local_commit_failed"}}
        with patch.object(upload_credentials, "run_account_live_check_inline", side_effect=authenticate) as inline, patch.object(
            platform_oauth, "obtain_platform_credentials", side_effect=error,
        ):
            with self.assertRaises(platform_oauth.PlatformOAuthError) as failure:
                upload_credentials.prepare_upload_credentials(self.context)
        self.assertIs(error, failure.exception)
        self.assertEqual(1, inline.call_count)
