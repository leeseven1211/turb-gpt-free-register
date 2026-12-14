"""协议改密沿用已配置的刷新驱动，不因局部变量缺失而失败。"""
import unittest
import json
import os
import uuid
from unittest.mock import patch

from cryptography.fernet import Fernet
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.password_reset_protocol_protocolpasswordresetrefreshtests_cases1 import ProtocolPasswordResetRefreshTestsCases1
from tests.accounts.password_reset_protocol_protocolpasswordresetrefreshtests_cases2 import ProtocolPasswordResetRefreshTestsCases2
from tests.accounts.password_reset_protocol_passwordrecoverysessioncontracttests_cases1 import PasswordRecoverySessionContractTestsCases1
from tests.accounts.password_reset_protocol_loginrequiredpasswordresetprimetests_cases1 import LoginRequiredPasswordResetPrimeTestsCases1
from tests.storage_support import password_reset_protocol_scenario
from tests.accounts.password_reset_samples import _Response as _Response, _ResetSession as _ResetSession


class ProtocolPasswordResetRefreshTests(ProtocolPasswordResetRefreshTestsCases1, ProtocolPasswordResetRefreshTestsCases2, unittest.TestCase):
    pass














class PasswordRecoverySessionContractTests(PasswordRecoverySessionContractTestsCases1, PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        loader = patch("config.runtime.load_values", return_value=None)
        loader.start()
        self.addCleanup(loader.stop)
        operations.init()
        self.email = "password-reset-contract@example.test"
        self.account_id = account_record_fixtures.create_account({
            "email": self.email,
            "access_token": "fixture-access",
            "extra_json": json.dumps({"preserved": True}),
            "account_status": "active",
        })
        execution_id = uuid.uuid4().hex
        source_id = uuid.uuid4().hex
        run_id = password_reset_protocol_scenario.setUp_database_12(execution_id, self.account_id, self.email, source_id)
        lease_token = operations.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        self.owner = {
            "email": self.email,
            "account_id": self.account_id,
            "purpose": "manual",
            "operation_run_id": run_id,
            "operation_execution_id": execution_id,
            "operation_lease_token": lease_token,
            "attempt_id": None,
            "registration_run_id": None,
            "registration_execution_id": None,
        }



class LoginRequiredPasswordResetPrimeTests(LoginRequiredPasswordResetPrimeTestsCases1, unittest.TestCase):
    class _Response:
        def __init__(self, status, payload):
            self.status_code = status
            self._payload = payload
            self.text = json.dumps(payload)

        def json(self):
            return self._payload

    class _Session:
        def __init__(self, response):
            self.response = response
            self.posted = None

        def get_auth_navigate_headers(self, **_kwargs):
            return {}

        def get_auth_headers(self, **_kwargs):
            return {}

        def get(self, *_args, **_kwargs):
            raise AssertionError("landing is already the password page")

        def post(self, url, **kwargs):
            self.posted = (url, kwargs)
            return self.response
