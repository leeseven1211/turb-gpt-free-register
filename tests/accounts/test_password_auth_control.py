"""补密码收尾保留主认证控制信号，候选会话捕获不吞结算控制。"""
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import auth, reset
from core.auth.protocol import session_state_steps
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import (
    OperationResourceCleanupPending, OperationSettlementConflict,
    OperationSettlementFenced, OperationSettlementPending,
)

EMAIL = "control@example.test"
CONTROL_TYPES = (OperationSettlementPending, OperationSettlementConflict,
                 OperationSettlementFenced, OperationResourceCleanupPending)


def control_signal(kind, marker):
    if kind is OperationResourceCleanupPending:
        return kind(cleanup=lambda: None, resource_identity=marker)
    return kind(marker)


class PasswordAuthControlTests(TestCase):
    def test_close_control_does_not_replace_primary_authentication_control(self):
        for primary_type in (OperationCancelled, *CONTROL_TYPES):
            with self.subTest(primary_type=primary_type.__name__):
                primary = control_signal(primary_type, "primary")
                cleanup = OperationSettlementConflict("cleanup")
                session = SimpleNamespace(session=SimpleNamespace(close=Mock(side_effect=cleanup)))
                with patch.object(auth, "get_account_login_credentials", return_value=("", "")), patch.object(
                    auth.db, "get_account_by_email", return_value={"id": 7, "email": EMAIL},
                ), patch.object(auth.login_steps, "_network_preflight_with_retry", return_value=(session, "authorize")), patch.object(
                    auth._password_auth_kernel, "authenticate_passwordless_session", side_effect=primary,
                ):
                    with self.assertRaises(primary_type) as caught:
                        auth.refresh_access_token(EMAIL)
                self.assertIs(primary, caught.exception)
                session.session.close.assert_called_once()

    def test_close_control_after_success_still_propagates(self):
        signal = OperationSettlementPending("cleanup")
        session = SimpleNamespace(session=SimpleNamespace(close=Mock(side_effect=signal)))
        with patch.object(auth, "get_account_login_credentials", return_value=("", "")), patch.object(
            auth.db, "get_account_by_email", return_value={"id": 7, "email": EMAIL},
        ), patch.object(auth.login_steps, "_network_preflight_with_retry", return_value=(session, "authorize")), patch.object(
            auth._password_auth_kernel, "authenticate_passwordless_session", return_value={"ok": True},
        ):
            with self.assertRaises(OperationSettlementPending) as caught:
                auth.refresh_access_token(EMAIL)
        self.assertIs(signal, caught.exception)

    def test_candidate_cookie_capture_control_is_never_marked_as_capture_failure(self):
        for control_type in CONTROL_TYPES:
            with self.subTest(control_type=control_type.__name__):
                signal = control_signal(control_type, "capture")
                result = {"ok": True, "password_auth_status": "verified", "auth_method": "password", "session": {}}
                def runner(email, **options):
                    return options["on_authenticated"](result, SimpleNamespace())
                with patch("core.accounts.liveness.service._refresh_execution_runner", return_value=runner), patch.object(
                    session_state_steps, "_cookie_payload", side_effect=signal,
                ):
                    with self.assertRaises(control_type) as caught:
                        reset._run_password_verification(EMAIL, "Candidate", account={"id": 7, "email": EMAIL},
                            proxy="", proxy_supplier=None, refresh_driver="protocol")
                self.assertIs(signal, caught.exception)
                self.assertNotIn("_session_capture_error", result)

    def test_callers_active_exception_does_not_replace_successful_cleanup_control(self):
        signal = OperationSettlementPending("cleanup")
        session = SimpleNamespace(session=SimpleNamespace(close=Mock(side_effect=signal)))
        prior = ValueError("caller")
        prior.__cause__ = OperationCancelled("caller-cancel")
        with patch.object(auth, "get_account_login_credentials", return_value=("", "")), patch.object(
            auth.db, "get_account_by_email", return_value={"id": 7, "email": EMAIL},
        ), patch.object(auth.login_steps, "_network_preflight_with_retry", return_value=(session, "authorize")), patch.object(
            auth._password_auth_kernel, "authenticate_passwordless_session", return_value={"ok": True},
        ):
            try:
                raise prior
            except ValueError:
                with self.assertRaises(OperationSettlementPending) as caught:
                    auth.refresh_access_token(EMAIL)
        self.assertIs(signal, caught.exception)
