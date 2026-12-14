"""密码重置收尾的真实会话及业务身份边界。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.accounts.password_setup import reset_completion
from core.kernels.protocol.local.plan_check import parse_accounts_check
from tests.accounts.password_reset_completion_fixture import (
    ACCOUNT, EMAIL, OWNER, REFERENCE, SESSION, TOKEN, _checkpoint, _completed_checkpoint, _private_cache,
    credential_reference as credential_reference,
)


def test_business_success_without_real_identity_does_not_confirm_completion():
    auth = {
        "ok": True,
        "access_token": TOKEN,
        "session": {**SESSION, "account": {}},
    }
    account = {key: value for key, value in ACCOUNT.items() if key != "chatgpt_account_id"}
    stored_account = {**account, "access_token": TOKEN}

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change") as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=auth["session"]),
        patch.object(reset_completion, "token_claims", return_value={}),
        patch.object(reset_completion, "check_account_plan", return_value={"ok": True, "account_id": "default"}),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=account,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is False
    assert result["cause_code"] == "business_identity_missing"
    complete_credentials.assert_not_called()


def test_private_session_readback_requires_nextauth_session_cookie():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}
    invalid_cache = {**_private_cache(), "cookies": [{"name": "oai-did", "value": "only-device"}]}

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change") as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=invalid_cache),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is False
    assert result["stage"] == "private_session_readback"
    complete_credentials.assert_not_called()


def test_completion_uses_response_account_id_instead_of_jwt_overwritten_account_id():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion, "save_manual_password_change_session"),
        patch.object(reset_completion, "complete_manual_password_change") as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "account_id": "jwt-account", "response_account_id": "acct-1"},
        ),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is True
    complete_credentials.assert_called_once()


def test_parse_accounts_check_preserves_response_identity_when_claims_override_account_id():
    payload = {
        "accounts": {
            "acct-1": {
                "account": {"account_id": "acct-1", "plan_type": "free"},
                "entitlement": {},
                "eligible_promo_campaigns": [],
                "eligible_offers": {"offers": []},
                "features": [],
            }
        }
    }
    result = parse_accounts_check(
        payload,
        token="fixture-token",
        token_claims=lambda _token: {"account_id": "jwt-account"},
    )

    assert result["account_id"] == "jwt-account"
    assert result["response_account_id"] == "acct-1"


def test_parse_accounts_check_does_not_treat_default_as_response_identity():
    payload = {
        "accounts": {
            "default": {
                "account": {},
                "entitlement": {},
                "eligible_promo_campaigns": [],
                "eligible_offers": {"offers": []},
                "features": [],
            }
        }
    }
    result = parse_accounts_check(payload, token="")

    assert result["account_id"] == "default"
    assert result["response_account_id"] == ""
