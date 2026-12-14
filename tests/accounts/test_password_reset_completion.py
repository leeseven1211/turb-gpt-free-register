"""协议改密后的凭据保存、核验与阶段收尾契约。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.accounts.password_setup import reset_completion
from core.kernels.protocol.local.plan_check import parse_accounts_check
from tests.accounts.password_reset_completion_fixture import (
    ACCOUNT, EMAIL, OWNER, REFERENCE, SESSION, TOKEN, _checkpoint, _completed_checkpoint, _private_cache,
    credential_reference as credential_reference,
)


def test_validate_password_session_rejects_session_token_mismatch():
    auth = {"ok": True, "access_token": TOKEN, "session": {**SESSION, "accessToken": "other-token"}}

    with pytest.raises(reset_completion.ResetCompletionError) as caught:
        reset_completion.validate_password_session(ACCOUNT, EMAIL, auth)

    assert caught.value.stage == "password_authentication"
    assert caught.value.cause_code == "session_token_mismatch"


def test_complete_password_reset_writes_readbacks_and_business_checks_without_secrets():
    auth = {
        "ok": True,
        "access_token": TOKEN,
        "session": SESSION,
        "auth_method": "password_mfa",
        "password_auth_status": "verified",
        "_protocol_session": object(),
    }
    stored_account = {
        **ACCOUNT,
        "access_token": TOKEN,
        "chatgpt_session": SESSION,
        "live_check_ok": True,
    }
    with (
        patch.object(reset_completion, "save_manual_password_change_session") as save_credentials,
        patch.object(
            reset_completion,
            "complete_manual_password_change",
            return_value=SimpleNamespace(recovery_id=91, state="confirmed"),
        ) as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "account_id": "acct-1", "response_account_id": "acct-1"},
        ) as business_check,
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
            proxy="fixture-proxy",
        )

    assert result["ok"] is True
    assert result["status"] == "success"
    assert result["password_confirmed"] is True
    assert result["credential_writeback"] == "confirmed"
    assert result["business_verification"] == "confirmed"
    assert TOKEN not in str(result)
    save_credentials.assert_called_once()
    assert save_credentials.call_args.args == (91,)
    assert save_credentials.call_args.kwargs["access_token"] == TOKEN
    assert save_credentials.call_args.kwargs["session_info"] == SESSION
    assert save_credentials.call_args.kwargs["protocol_session"] is auth["_protocol_session"]
    assert "verified_password" not in save_credentials.call_args.kwargs
    complete_credentials.assert_called_once_with(
        91, expected_version=1, access_token=TOKEN, verification_reference=REFERENCE, **OWNER,
    )
    business_check.assert_called_once_with(
        TOKEN, proxy="fixture-proxy", session=None,
    )


def test_complete_password_reset_keeps_confirmed_fact_when_business_check_fails():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN, "chatgpt_session": SESSION}

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change") as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": False, "http_status": 401, "error": "token_revoked"},
        ),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is False
    assert result["password_confirmed"] is True
    assert result["stage"] == "business_verification"
    assert result["cause_code"] == "token_revoked"
    assert result["retryable"] is False
    complete_credentials.assert_not_called()


@pytest.mark.parametrize(
    ("business", "cause_code", "error_category"),
    [
        (
            {
                "ok": False,
                "http_status": 401,
                "error": "AT已过期/失效，请手动查活刷新",
                "response_preview": '{"error":{"code":"token_revoked"}}',
            },
            "token_revoked",
            "auth",
        ),
        (
            {"ok": False, "http_status": 403, "error": "HTTP 403"},
            "http_403",
            "security",
        ),
        (
            {"ok": False, "http_status": 200, "error": "响应不是 JSON 对象"},
            "response_invalid",
            "response",
        ),
    ],
)
def test_business_failure_uses_safe_http_and_preview_classification(
    business, cause_code, error_category
):
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change"),
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(reset_completion, "check_account_plan", return_value=business),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["cause_code"] == cause_code
    assert result["error_category"] == error_category
    assert "AT已过期" not in result["message"]
    assert "response_preview" not in str(result)


def test_complete_password_reset_closes_every_reported_stage_on_success_and_failure():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}
    events: list[tuple[str, str]] = []

    def record_report(*, stage, state, message="", detail=None):
        events.append((stage, state))

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change"),
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "response_account_id": "acct-1"},
        ),
    ):
        ok_res = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
            report=record_report,
        )

    assert ok_res["ok"] is True
    assert events == [
        ("password_authentication", "running"),
        ("password_authentication", "success"),
        ("credential_writeback", "running"),
        ("credential_writeback", "success"),
        ("credential_readback", "running"),
        ("credential_readback", "success"),
        ("private_session_readback", "running"),
        ("private_session_readback", "success"),
        ("business_verification", "running"),
        ("business_verification", "success"),
        ("credential_completion", "running"),
        ("credential_completion", "success"),
    ]

    fail_events: list[tuple[str, str]] = []
    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change"),
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": False, "error": "http_401"},
        ),
    ):
        fail_res = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
            report=lambda *, stage, state, message="", detail=None: fail_events.append((stage, state)),
        )

    assert fail_res["ok"] is False
    assert fail_events[-2:] == [
        ("business_verification", "running"),
        ("business_verification", "failed"),
    ]
