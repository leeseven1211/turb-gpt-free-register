"""协议改密的恢复分支、发码时间和新会话交接。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import reset
from core.codex.auth_page import AuthPageResponseHeadersError
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response


class PasswordResetP1Case(TestCase):
    email = "password-reset@example.test"
    account = {"id": 42, "email": email, "access_token": "old-token",
               "extra_json": {"account_password": "Old-password-42"}}

    def _run_reset(self, *, state="prepared", verification=None, clock=None, completion_pending=None,
                   validation_error=None, refresh_before_reset=False, authorize_landing=None,
                   preflight_session=None, send_error=None, reset_landing=None, send_payload=None,
                   report=None, final_payload=None, completion_result=None):
        recovery = Mock()
        recovery.checkpoint = SimpleNamespace(
            state=state, password="Candidate-password-42",
            completion_pending=(state == "confirmed") if completion_pending is None else completion_pending,
            recovery_id=8, version=2,
        )
        recovery.prepare.return_value = "Candidate-password-42"
        recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
        recovery.mark_unknown.side_effect = lambda: setattr(recovery.checkpoint, "state", "unknown")

        def confirm(*_args, **_kwargs):
            recovery.checkpoint.state = "confirmed"
            return "Candidate-password-42"

        recovery.confirm.side_effect = confirm
        session = _ResetSession([
            _Response(200, {"page": {"type": "new_password"}}), _Response(200, final_payload),
        ])
        if authorize_landing or reset_landing is not None:
            def navigate(url, **_kwargs):
                response = _Response(200)
                response.url = (authorize_landing or url) if url.endswith("/authorize") else url
                if "/reset-password" in url and reset_landing is not None:
                    response.status_code, response.url = reset_landing
                return response
            session.get = navigate
        sent_at = []
        waited_after = []
        fixture_auth = {"ok": True, "password_auth_status": "verified", "auth_method": "password",
                        "access_token": "new-token", "session": {"accessToken": "new-token",
                        "user": {"email": self.email, "id": "u1"}, "account": {"id": "a1"}}}
        with ExitStack() as stack:
            for name, value in (
                ("core.db.get_account_by_email", self.account),
                ("core.storage.accounts.protocol_sessions.load_session", {}),
                ("core.storage.accounts.device_profiles.load_profile", {}),
            ):
                stack.enter_context(patch(name, return_value=value))
            for name in (
                "core.storage.accounts.protocol_sessions.save_session",
                "core.storage.accounts.device_profiles.remember_session",
            ):
                stack.enter_context(patch(name))
            stack.enter_context(patch("core.auth.browser.password_recovery.PasswordRecoverySession", return_value=recovery))
            stack.enter_context(patch("core.db.get_account_chatgpt_session", return_value={
                **fixture_auth["session"], "accessToken": self.account["access_token"],
            }))
            stack.enter_context(patch.object(reset, "_session_stale", return_value=False))
            stack.enter_context(patch.object(
                reset, "_network_preflight_with_retry",
                return_value=(preflight_session or session, "https://auth.openai.com/authorize"),
            ))
            if send_payload is None:
                send = stack.enter_context(patch.object(
                    reset, "_send_reset_otp",
                    side_effect=send_error or (lambda *_a, **_k: sent_at.append(clock[0] if clock else 0)),
                ))
            else:
                session._post_responses.insert(0, _Response(200, send_payload))
                send = stack.enter_context(patch.object(reset, "_send_reset_otp", wraps=reset._send_reset_otp))
            diagnostics = stack.enter_context(patch.object(
                reset, "_capture_reset_request_error", create=True,
                return_value={
                    "method": "POST",
                    "endpoint": "password_reset_send_otp",
                    "exception_type": "RequestError",
                    "exception_module": "exceptions",
                    "native_wreq_error": True,
                    "native_category": "request",
                    "native_source": "incomplete_message",
                    "causes": [],
                    "cause_chain_truncated": False,
                    "private_artifact_written": True,
                },
            ))

            def wait(_email, after_ts, **_kwargs):
                waited_after.append(after_ts)
                return "123456"

            stack.enter_context(patch.object(reset, "_wait_reset_otp", side_effect=wait))
            stack.enter_context(patch.object(reset, "request_sentinel_token", return_value="sentinel"))
            stack.enter_context(patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")))
            verify = stack.enter_context(patch.object(reset, "_run_password_verification", return_value=verification or fixture_auth))
            if clock is not None:
                def tick():
                    clock[0] += 1
                    return clock[0]
                stack.enter_context(patch.object(reset.time, "time", side_effect=tick))
            # 只替代外部收尾边界；收尾模块另有真实 PostgreSQL 与 HTTP 契约测试。
            complete = stack.enter_context(patch.object(reset, "_complete_reset", create=True, return_value=completion_result or {
                "ok": True, "status": "success", "password_reset": "confirmed",
                "password_confirmed": True, "credentials_saved": True, "business_verified": True,
            }))
            stack.enter_context(patch.object(
                reset, "_validate_reset_auth", create=True,
                return_value=fixture_auth["session"], side_effect=validation_error,
            ))
            stack.enter_context(patch.object(reset, "_check_reset_mailbox", create=True))
            refreshed = stack.enter_context(patch.object(reset, "_refresh_before_reset", return_value=None))
            result = reset.run_protocol_password_reset(
                self.email, execution_fence={"run_id": 7, "execution_id": "worker", "lease_token": "lease"},
                refresh_before_reset=refresh_before_reset, report=report,
            )
            recovery.refresh_before_reset = refreshed
        return result, recovery, send, verify, complete, sent_at, waited_after
