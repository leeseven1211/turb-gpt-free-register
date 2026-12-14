from __future__ import annotations
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock, patch
from core.operations import task_gateway
from tests.accounts.email_change_samples import _Response




class EmailChangeEligibilityTestsCases1:
    def test_email_prepare_failure_summary_redacts_supplier_email(self):
        from core.accounts.email_change.service import _safe_local_failure_message

        summary = _safe_local_failure_message(
            "邮箱准备失败",
            RuntimeError(
                "所选邮箱来源 email_butler 领取失败: EmailButlerClientError: "
                "Email Butler 请求失败 (/mailboxes/alice@example.test/messages): HTTP 409"
            ),
        )

        self.assertEqual("邮箱准备失败: Email Butler 领取失败（HTTP 409）", summary)
        self.assertNotIn("alice@example.test", summary)

    def test_submit_rejects_too_new_account_before_email_source_check(self):
        from core.accounts.email_change import service as email_change_service

        account = {
            "id": 7,
            "email": "account@example.test",
            "access_token": "at-test",
            "created_at": datetime.now(timezone.utc) - timedelta(hours=23),
        }
        with patch.object(email_change_service.db, "get_account", return_value=account), patch(
            "core.runtime.capabilities.require_email_source",
            return_value=(True, ""),
        ) as source_ready, patch.object(task_gateway, "submit_durable_operation") as submit:
            result = email_change_service.submit_email_change(
                7,
                source="email_butler",
                dispatch=False,
            )

        self.assertFalse(result["accepted"])
        self.assertIn("注册时间不足", result["error"])
        source_ready.assert_not_called()
        submit.assert_not_called()

    def test_submit_allows_account_past_minimum_age(self):
        from core.accounts.email_change import service as email_change_service

        account = {
            "id": 7,
            "email": "account@example.test",
            "access_token": "at-test",
            "created_at": datetime.now(timezone.utc) - timedelta(hours=25),
        }
        with patch.object(email_change_service.db, "get_account", return_value=account), patch(
            "core.runtime.capabilities.require_email_source",
            return_value=(True, ""),
        ), patch.object(
            task_gateway,
            "submit_durable_operation",
            return_value={"accepted": True, "task_id": 9, "run_id": 10},
        ) as submit:
            result = email_change_service.submit_email_change(
                7,
                source="email_butler",
                dispatch=False,
            )

        self.assertTrue(result["accepted"])
        submit.assert_called_once()

    def test_change_request_includes_account_context_from_access_token(self):
        from core.accounts.email_change.service import EmailChangeProtocol

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response({"success": True})
        with patch(
            "core.accounts.plans.client.token_claims",
            return_value={"account_id": "account-test"},
        ):
            EmailChangeProtocol().begin(
                session,
                "at-test",
                "new-user@example.test",
            )

        headers = session.post.call_args.kwargs["headers"]
        self.assertEqual("account-test", headers["chatgpt-account-id"])

    def test_recent_login_error_code_is_recognized_without_message_matching(self):
        from core.accounts.email_change.service import RemoteRequestRejected, _is_reauth_required

        exc = RemoteRequestRejected(
            "change_email begin rejected",
            http_status=403,
            remote_error_code="recent_login_required",
        )

        self.assertTrue(_is_reauth_required(exc))

    def test_begin_401_is_recognized_as_recent_login_requirement(self):
        from core.accounts.email_change.service import RemoteRequestRejected, _is_reauth_required

        exc = RemoteRequestRejected(
            "change_email begin rejected",
            http_status=401,
        )

        self.assertTrue(_is_reauth_required(exc))

    def test_non_auth_rejection_is_not_reclassified_as_recent_login(self):
        from core.accounts.email_change.service import RemoteRequestRejected, _is_reauth_required

        exc = RemoteRequestRejected(
            "change_email begin rejected",
            http_status=403,
            remote_error_code="account_policy_denied",
        )

        self.assertFalse(_is_reauth_required(exc))

    def test_change_request_does_not_replay_after_transport_failure(self):
        from core.accounts.email_change.service import EmailChangeProtocol

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.side_effect = ConnectionError("TLS reset")

        with self.assertRaises(ConnectionError):
            EmailChangeProtocol().begin(session, "at-test", "new@example.test")

        self.assertEqual(1, session.post.call_count)

    def test_explicit_reauth_retries_begin_once_and_uses_old_mailbox(self):
        from core.accounts.email_change.service import begin_change_with_optional_reauth

        session = Mock()
        fresh_session = Mock()
        first = RuntimeError("reauth_required")
        fresh = {
            "access_token": "fresh-at",
            "protocol_session": fresh_session,
        }
        with patch(
            "core.accounts.email_change.service.EmailChangeProtocol.prepare_begin",
            return_value=Mock(),
        ), patch(
            "core.accounts.email_change.service.EmailChangeProtocol.begin",
            side_effect=[first, {"success": True}],
        ) as begin, patch(
            "core.accounts.email_change.reauth.perform_recent_login",
            return_value=fresh,
        ) as recent_login:
            result = begin_change_with_optional_reauth(
                session,
                account_id=7,
                current_email="old@example.test",
                current_source="outlook",
                new_email="new@example.test",
                access_token="old-at",
            )

        self.assertEqual("fresh-at", result.access_token)
        self.assertTrue(result.reauthenticated)
        self.assertIs(fresh_session, result.session)
        self.assertEqual(2, begin.call_count)
        self.assertIs(session, begin.call_args_list[0].args[0])
        self.assertIs(fresh_session, begin.call_args_list[1].args[0])
        recent_login.assert_called_once()
        self.assertEqual("old@example.test", recent_login.call_args.kwargs["email"])
        self.assertEqual("outlook", recent_login.call_args.kwargs["email_source"])

    def test_bare_proxy_403_after_recent_login_is_not_replayed(self):
        from core.accounts.email_change.service import RemoteRequestRejected, begin_change_with_optional_reauth

        session = Mock()
        proxy_session = Mock()
        proxy_session.proxy = "socks5://proxy.example:1080"
        first = RemoteRequestRejected(
            "recent login required",
            http_status=401,
        )
        proxy_forbidden = RemoteRequestRejected(
            "change email begin rejected",
            http_status=403,
        )
        with patch(
            "core.accounts.email_change.service.EmailChangeProtocol.prepare_begin",
            return_value=Mock(),
        ), patch(
            "core.accounts.email_change.service.EmailChangeProtocol.begin",
            side_effect=[first, proxy_forbidden],
        ) as begin, patch(
            "core.accounts.email_change.reauth.perform_recent_login",
            return_value={"access_token": "proxy-at", "protocol_session": proxy_session},
        ) as recent_login:
            with self.assertRaises(RemoteRequestRejected):
                begin_change_with_optional_reauth(
                    session,
                    account_id=7,
                    current_email="old@example.test",
                    current_source="outlook",
                    new_email="new@example.test",
                    access_token="old-at",
                )

        self.assertEqual(2, begin.call_count)
        recent_login.assert_called_once()

    def test_remote_rejection_records_only_safe_response_metadata(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {"error": "forbidden"},
            status_code=403,
            headers={
                "content-type": "text/html; charset=UTF-8",
                "server": "cloudflare",
                "cf-mitigated": "challenge",
                "cf-ray": "sensitive-ray-id",
                "set-cookie": "secret-cookie",
            },
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new@example.test")

        exc = caught.exception
        self.assertEqual("text/html", exc.response_content_type)
        self.assertEqual("cloudflare", exc.response_server)
        self.assertTrue(exc.cf_mitigated)
        self.assertTrue(exc.cf_ray_present)
        self.assertNotIn("sensitive-ray-id", str(exc))
        self.assertFalse(hasattr(exc, "response_headers"))
