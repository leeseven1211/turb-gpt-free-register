"""已完成密码重置的只读复验与失败结果。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.accounts.password_setup import reset_completion
from core.kernels.protocol.local.plan_check import parse_accounts_check
from tests.accounts.password_reset_completion_fixture import (
    ACCOUNT, EMAIL, OWNER, REFERENCE, SESSION, TOKEN, _checkpoint, _completed_checkpoint, _private_cache,
    credential_reference as credential_reference,
)


def test_completed_checkpoint_rerun_only_reads_and_verifies():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion, "save_manual_password_change_session") as save_credentials,
        patch.object(reset_completion, "complete_manual_password_change") as complete_credentials,
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "account_id": "acct-1", "response_account_id": "acct-1"},
        ),
    ):
        result = reset_completion.complete_password_reset(
            recovery=_completed_checkpoint(),
            owner=OWNER,
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is True
    save_credentials.assert_not_called()
    complete_credentials.assert_not_called()


def test_verify_completed_password_reset_is_read_only():
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "account_id": "acct-1", "response_account_id": "acct-1"},
        ),
    ):
        result = reset_completion.verify_completed_password_reset(
            account=ACCOUNT,
            email=EMAIL,
            auth=auth,
        )

    assert result["ok"] is True
    assert result["completion_pending"] is False
    assert result["completed_recheck"] is True
    assert result["mutation_submitted"] is False
    assert result["action_dispatched"] is False


def test_verify_completed_password_reset_without_auth_reads_saved_credentials():
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=SESSION),
        patch.object(
            reset_completion,
            "check_account_plan",
            return_value={"ok": True, "account_id": "acct-1", "response_account_id": "acct-1"},
        ),
    ):
        result = reset_completion.verify_completed_password_reset(
            account=ACCOUNT,
            email=EMAIL,
            auth=None,
        )

    assert result["ok"] is True
    assert result["completion_pending"] is False
    assert result["completed_recheck"] is True


def test_verify_completed_password_reset_session_readback_error_keeps_completed_fact():
    stored_account = {**ACCOUNT, "access_token": TOKEN}

    with (
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(
            reset_completion.db,
            "get_account_chatgpt_session",
            side_effect=RuntimeError("session store unavailable"),
        ),
    ):
        result = reset_completion.verify_completed_password_reset(
            account=ACCOUNT,
            email=EMAIL,
            auth=None,
        )

    assert result["ok"] is False
    assert result["stage"] == "credential_readback"
    assert result["cause_code"] == "credential_readback_failed"
    assert result["completion_pending"] is False
    assert result["completed_recheck"] is True
    assert result["mutation_submitted"] is False
    assert result["action_dispatched"] is False


@pytest.mark.parametrize("entry", ["complete", "verify"])
@pytest.mark.parametrize("failure", ["authentication", "readback", "business"])
def test_completed_rerun_failures_never_reopen_completion_pending(entry, failure):
    auth = {"ok": True, "access_token": TOKEN, "session": SESSION}
    if failure == "authentication":
        auth = {"ok": False, "error": "password_rejected"}
    stored_account = {**ACCOUNT, "access_token": TOKEN}
    save_credentials = Mock()
    complete_credentials = Mock()
    saved_session = SESSION if failure != "readback" else None
    business = (
        {"ok": True, "account_id": "jwt-account", "response_account_id": "acct-1"}
        if failure != "business"
        else {"ok": False, "http_status": 401, "error": "token_revoked"}
    )

    with (
        patch.object(reset_completion, "save_manual_password_change_session", save_credentials),
        patch.object(reset_completion, "complete_manual_password_change", complete_credentials),
        patch.object(reset_completion.protocol_sessions, "load_session", return_value=_private_cache()),
        patch.object(reset_completion.db, "get_account", return_value=stored_account),
        patch.object(reset_completion.db, "get_account_chatgpt_session", return_value=saved_session),
        patch.object(reset_completion, "check_account_plan", return_value=business),
    ):
        if entry == "complete":
            result = reset_completion.complete_password_reset(
                recovery=_completed_checkpoint(),
                owner=OWNER,
                account=ACCOUNT,
                email=EMAIL,
                auth=auth,
            )
        else:
            result = reset_completion.verify_completed_password_reset(
                account=ACCOUNT,
                email=EMAIL,
                auth=auth,
            )

    assert result["ok"] is False
    assert result["completion_pending"] is False
    assert result["completed_recheck"] is True
    assert result["password_reset"] == "confirmed"
    save_credentials.assert_not_called()
    complete_credentials.assert_not_called()
