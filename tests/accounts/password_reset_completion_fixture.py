"""密码重置收尾离线测试的账号、会话及凭据引用夹具。"""
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.accounts.password_setup import reset_completion
from core.storage.accounts.credentials import CredentialReference

EMAIL = "reset@example.test"
TOKEN = "fresh-token"
SESSION = {
    "accessToken": TOKEN,
    "user": {"id": "user-1", "email": EMAIL},
    "account": {"id": "acct-1", "planType": "free"},
}
ACCOUNT = {
    "id": 7,
    "email": EMAIL,
    "user_id": "user-1",
    "chatgpt_account_id": "acct-1",
}
OWNER = {
    "account_id": 7,
    "operation_run_id": 11,
    "operation_execution_id": "execution-1",
    "operation_lease_token": "lease-1",
}


def _checkpoint():
    return SimpleNamespace(recovery_id=91, state="confirmed", version=1)


def _completed_checkpoint():
    return SimpleNamespace(recovery_id=91, state="confirmed", version=2, completion_pending=False)


def _private_cache():
    return {
        "cookies": [{"name": "__Secure-next-auth.session-token", "value": "cookie-value"}],
        "device_id": "device-1",
        "browser_profile": {"screen_width": 1440},
        "user_id": "user-1",
        "chatgpt_account_id": "acct-1",
    }



REFERENCE = CredentialReference(7, 3, 17, TOKEN)


@pytest.fixture(autouse=True)
def credential_reference():
    with patch("core.storage.accounts.credentials.current_reference", return_value=REFERENCE):
        yield REFERENCE
