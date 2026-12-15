from __future__ import annotations
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.email_change import execution, followup




class EmailChangeCloseoutTestsCases1:
    def test_successful_email_change_closes_consumed_email_as_used(self):
        from core.accounts.email_change import service as email_change_service

        with patch.object(
            email_change_service.email_provider,
            "release_email",
            return_value="email_butler",
        ) as release_email:
            result = email_change_service._finalize_consumed_email(
                "new@example.test",
                7,
                "email_butler",
            )

        self.assertEqual("success", result["status"])
        release_email.assert_called_once_with(
            "new@example.test",
            status="used",
            source="email_butler",
            note="账号 #7 邮箱换绑成功",
        )

    def test_email_closeout_failure_is_reported_without_raising(self):
        from core.accounts.email_change import service as email_change_service

        with patch.object(
            email_change_service.email_provider,
            "release_email",
            side_effect=RuntimeError("Email Butler release failed"),
        ):
            result = email_change_service._finalize_consumed_email(
                "new@example.test",
                7,
                "email_butler",
            )

        self.assertEqual("failed", result["status"])
        self.assertEqual("RuntimeError", result["error_type"])

    def test_successful_email_change_invokes_email_closeout(self):
        from core.accounts.email_change import service as email_change_service

        class _Context:
            account_id = 7
            run_id = 29
            execution_fence = {"run_id": 29, "execution_id": "fixture", "lease_token": "test"}
            task_id = 30
            email = "old@example.test"
            run = {"data": {"email_source": "email_butler", "remail_acquisition_id": "change:30"}, "trigger": "test"}
            config_snapshot = {"email_change_enabled": True}

            def report(self, **event):
                return None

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
        initial_account = {
            "email": "old@example.test",
            "email_source": "icloud_hide",
            "access_token": "old-at",
        }
        updated_account = {
            "email": "new@example.test",
            "email_source": "email_butler",
            "access_token": "fresh-at",
        }

        with (
            patch.object(email_change_service.db, "get_account", side_effect=[initial_account, updated_account]),
            patch.object(email_change_service.db, "get_account_by_email", return_value=None),
            patch.object(email_change_service.email_provider, "validate_email_source", return_value="email_butler"),
            patch("core.browser.traffic.record_unavailable"),
            patch.object(email_change_service.db, "claim_account_email_change", return_value=True),
            patch.object(email_change_service.email_provider, "acquire_email", return_value="new@example.test"),
            patch.object(email_change_service.db, "mark_account_email_change_running", return_value=True),
            patch.object(execution, "acquire_account_proxy", return_value=route),
            patch.object(execution, "_account_stable_identity", return_value=identity),
            patch("core.auth.protocol.session.BrowserSession", return_value=session),
            patch.object(execution, "begin_change_with_optional_reauth", return_value=begin),
            patch.object(email_change_service.email_provider, "wait_for_otp", return_value="123456"),
            patch.object(email_change_service.EmailChangeProtocol, "prepare_verify", return_value=Mock()),
            patch.object(email_change_service.EmailChangeProtocol, "verify"),
            patch.object(email_change_service.email_provider, "email_material_line", return_value="new@example.test"),
            patch.object(email_change_service.db, "finish_account_email_change", return_value=True),
            patch.object(followup, "_enqueue_live_check_child", return_value={"accepted": False}),
            patch.object(
                execution,
                "_finalize_consumed_email",
                return_value={
                    "status": "failed",
                    "source": "email_butler",
                    "error_type": "EmailButlerClientError",
                },
            ) as finalize,
        ):
            result = email_change_service._handle_email_change(context)

        self.assertEqual("success", result.status)
        self.assertIn("邮箱服务收口失败", result.message)
        self.assertEqual("failed", result.summary["email_closeout"]["status"])
        finalize.assert_called_once_with("new@example.test", 7, "email_butler")
