from __future__ import annotations
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.email_change import execution, mailbox




class EmailChangeLoggingTestsCases1:
    def test_email_butler_owned_target_is_marked_used_and_reacquired(self):
        from core.accounts.email_change import service as email_change_service

        context = self._guard_context()
        with (
            patch.object(email_change_service.email_provider, "acquire_email", side_effect=[
                "used@example.test",
                "fresh@example.test",
            ]) as acquire_email,
            patch.object(email_change_service.db, "get_account_by_email", side_effect=[
                {"id": 99, "email": "used@example.test"},
                None,
            ]),
            patch.object(email_change_service.email_provider, "release_email") as release_email,
        ):
            target, failure = email_change_service._acquire_email_change_target(
                context,
                account_id=7,
                source="email_butler",
                current_email="old@example.test",
            )

        self.assertIsNone(failure)
        self.assertEqual("fresh@example.test", target)
        self.assertEqual(2, acquire_email.call_count)
        self.assertEqual([call.kwargs["acquisition_id"] for call in acquire_email.call_args_list], ["change:30", "change:30:duplicate:1"])
        release_email.assert_called_once_with(
            "used@example.test",
            status="used",
            source="email_butler",
            note="本地账号 #99 已使用该邮箱",
        )
        self.assertEqual("running", context.events[-1]["state"])
        self.assertIn("正在重新领取", context.events[-1]["message"])

    def test_email_butler_owned_target_stops_when_used_closeout_fails(self):
        from core.accounts.email_change import service as email_change_service

        context = self._guard_context()
        with (
            patch.object(email_change_service.email_provider, "acquire_email", return_value="used@example.test") as acquire_email,
            patch.object(email_change_service.db, "get_account_by_email", return_value={"id": 99, "email": "used@example.test"}),
            patch.object(email_change_service.email_provider, "release_email", side_effect=RuntimeError("closeout failed")),
        ):
            target, failure = email_change_service._acquire_email_change_target(
                context,
                account_id=7,
                source="email_butler",
                current_email="old@example.test",
            )

        self.assertEqual("used@example.test", target)
        self.assertEqual("failed", failure.status)
        self.assertEqual("email_change_target_in_use", failure.summary["cause_code"])
        acquire_email.assert_called_once()

    def test_target_owned_by_another_account_finishes_source_without_remote_begin(self):
        from core.accounts.email_change import service as email_change_service

        context = self._guard_context()
        route = Mock()
        begin = Mock()
        with (
            patch.object(email_change_service.db, "get_account", return_value=self._source_account()),
            patch.object(email_change_service.db, "get_account_by_email", return_value={"id": 99, "email": "taken@example.test"}),
            patch.object(email_change_service.email_provider, "validate_email_source", return_value="outlook"),
            patch("core.browser.traffic.record_unavailable"),
            patch.object(email_change_service.db, "claim_account_email_change", return_value=True) as claim,
            patch.object(email_change_service.email_provider, "acquire_email", return_value="  Taken@Example.test "),
            patch.object(email_change_service.db, "mark_account_email_change_running") as mark_running,
            patch.object(execution, "acquire_account_proxy", return_value=route) as acquire_proxy,
            patch.object(execution, "begin_change_with_optional_reauth", return_value=begin) as begin_call,
            patch.object(email_change_service.db, "finish_account_email_change", return_value=True) as finish,
            patch.object(mailbox, "_release_unconsumed") as release,
        ):
            result = email_change_service._handle_email_change(context)

        self.assertEqual("failed", result.status)
        self.assertEqual("email_change_target_in_use", result.summary["cause_code"])
        self.assertEqual(7, result.summary["account_id"])
        self.assertFalse(result.summary.get("target_email"))
        finish.assert_called_once_with(
            7, **claim.call_args.kwargs,
            ok=False,
            new_email="Taken@Example.test",
            source="outlook",
            error="目标邮箱已被本地账号占用，已停止换绑",
        )
        mark_running.assert_not_called()
        acquire_proxy.assert_not_called()
        begin_call.assert_not_called()
        release.assert_not_called()
        self.assertTrue(all("Taken@Example.test" not in str(event) for event in context.events))

    def test_archived_or_disabled_account_email_remains_unavailable(self):
        from core.accounts.email_change import service as email_change_service

        for owner in (
            {"id": 99, "email": "taken@example.test", "archived": True},
            {"id": 100, "email": "taken@example.test", "deactivated": True},
        ):
            with self.subTest(owner=owner):
                context = self._guard_context()
                with (
                    patch.object(email_change_service.db, "get_account", return_value=self._source_account()),
                    patch.object(email_change_service.db, "get_account_by_email", return_value=owner),
                    patch.object(email_change_service.email_provider, "validate_email_source", return_value="outlook"),
                    patch("core.browser.traffic.record_unavailable"),
                    patch.object(email_change_service.db, "claim_account_email_change", return_value=True),
                    patch.object(email_change_service.email_provider, "acquire_email", return_value="taken@example.test"),
                    patch.object(execution, "acquire_account_proxy") as acquire_proxy,
                    patch.object(execution, "begin_change_with_optional_reauth") as begin_call,
                    patch.object(email_change_service.db, "finish_account_email_change", return_value=True) as finish,
                    patch.object(mailbox, "_release_unconsumed") as release,
                ):
                    result = email_change_service._handle_email_change(context)

                self.assertEqual("email_change_target_in_use", result.summary["cause_code"])
                self.assertEqual(7, finish.call_args.args[0])
                acquire_proxy.assert_not_called()
                begin_call.assert_not_called()
                release.assert_not_called()

    def test_same_email_guard_finishes_source_without_releasing_bound_mailbox(self):
        from core.accounts.email_change import service as email_change_service

        context = self._guard_context()
        with (
            patch.object(email_change_service.db, "get_account", return_value=self._source_account()),
            patch.object(email_change_service.email_provider, "validate_email_source", return_value="outlook"),
            patch("core.browser.traffic.record_unavailable"),
            patch.object(email_change_service.db, "claim_account_email_change", return_value=True) as claim,
            patch.object(email_change_service.email_provider, "acquire_email", return_value=" OLD@example.test "),
            patch.object(email_change_service.db, "finish_account_email_change", return_value=True) as finish,
            patch.object(mailbox, "_release_unconsumed") as release,
            patch.object(execution, "acquire_account_proxy") as acquire_proxy,
            patch.object(execution, "begin_change_with_optional_reauth") as begin_call,
        ):
            result = email_change_service._handle_email_change(context)

        self.assertEqual("failed", result.status)
        self.assertEqual("email_change_same_email", result.summary["cause_code"])
        finish.assert_called_once_with(
            7, **claim.call_args.kwargs,
            ok=False,
            new_email="OLD@example.test",
            source="outlook",
            error="领取到的邮箱与当前邮箱相同，已停止换绑",
        )
        release.assert_not_called()
        acquire_proxy.assert_not_called()
        begin_call.assert_not_called()

    def test_email_change_progress_omits_allocated_mailbox(self):
        from core.accounts.email_change import service as email_change_service

        class _Context:
            account_id = 7
            run_id = 29
            execution_fence = {"run_id": 29, "execution_id": "fixture", "lease_token": "test"}
            task_id = 30
            email = "old@example.test"
            run = {"data": {"email_source": "outlook", "remail_acquisition_id": "change:30"}, "trigger": "test"}
            config_snapshot = {"email_change_enabled": True}

            def __init__(self):
                self.events = []

            def report(self, **event):
                self.events.append(event)

            @contextmanager
            def lease(self, *, resource_family, scope_kind="step"):
                yield None

            def register_cleanup(self, cleanup, *, key, blocking=True):
                self.cleanup = cleanup

            def add_settlement_obligation(self, *args, **kwargs):
                self.obligation = (args, kwargs)

            def checkpoint(self):
                return None

            def remote_request_started(self, *args, **kwargs):
                return None

            def remote_request_receipt(self, *args, **kwargs):
                return None

        context = _Context()
        route = SimpleNamespace(
            provider="synthetic",
            proxy_url="",
            public_dict=lambda: {},
            release=Mock(),
        )
        session = Mock()
        identity = SimpleNamespace(session_payload=lambda: {})
        begin = email_change_service.BeginChangeResult(
            session=session,
            access_token="fresh-at",
            after_ts=123.0,
            reauthenticated=False,
        )
        account = {
            "email": "old@example.test",
            "email_source": "outlook",
            "access_token": "old-at",
        }

        with patch.object(email_change_service.db, "get_account", return_value=account), \
            patch.object(email_change_service.db, "get_account_by_email", return_value=None), \
            patch.object(email_change_service.email_provider, "validate_email_source", return_value="outlook"), \
            patch("core.browser.traffic.record_unavailable"), \
            patch.object(email_change_service.db, "claim_account_email_change", return_value=True), \
            patch.object(email_change_service.email_provider, "acquire_email", return_value="new@example.test"), \
            patch.object(email_change_service.db, "mark_account_email_change_running", return_value=True), \
            patch.object(execution, "acquire_account_proxy", return_value=route), \
            patch.object(execution, "_account_stable_identity", return_value=identity), \
            patch("core.auth.protocol.session.BrowserSession", return_value=session), \
            patch.object(execution, "begin_change_with_optional_reauth", return_value=begin) as begin_call, \
            patch.object(email_change_service.email_provider, "wait_for_otp", side_effect=RuntimeError("mailbox wait timed out")), \
            patch.object(email_change_service.db, "finish_account_email_change", return_value=True):
            result = email_change_service._handle_email_change(context)

        self.assertEqual("request_unknown", result.status)
        begin_call.assert_called_once()
        self.assertIn(
            ("email", "success", "新邮箱已领取"),
            [(item["stage"], item["state"], item["message"]) for item in context.events],
        )
        self.assertIn(
            ("email_otp", "running", "等待新邮箱验证码"),
            [(item["stage"], item["state"], item["message"]) for item in context.events],
        )
