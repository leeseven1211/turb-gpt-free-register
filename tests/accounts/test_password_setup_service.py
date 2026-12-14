"""协议补密码的真实私有检查点、执行围栏及服务编排。"""
from __future__ import annotations

import importlib
import json
import os
import uuid
from contextlib import nullcontext
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage.accounts import password_recovery as store
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.password_setup_service_passwordsetupstoretests_cases1 import PasswordSetupStoreTestsCases1
from tests.accounts.password_setup_service_passwordsetupservicetests_cases1 import PasswordSetupServiceTestsCases1
from tests.accounts.password_setup_service_passwordsetupservicetests_cases2 import PasswordSetupServiceTestsCases2
from tests.accounts.password_setup_service_passwordsetupservicetests_cases3 import PasswordSetupServiceTestsCases3
from tests.storage_support import password_setup_service_scenario
from tests.accounts.password_setup_samples import matching_session as matching_session, identity_token as identity_token






class PasswordSetupFixture:
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        # 临时 schema 没有迁移配置库：让配置读取按文件/环境默认值走，而不是抛 config_not_migrated。
        loader = patch("config.runtime.load_values", return_value=None)
        loader.start()
        self.addCleanup(loader.stop)
        operations.init()
        self.email = "add-password@example.test"
        self.account_id = account_record_fixtures.create_account({
            "email": self.email, "access_token": "old-token", "password": "mail-only-password",
            "extra_json": json.dumps({"preserved": 42}), "account_status": "active",
        })
        self.owner = self.make_owner()

    def make_owner(self, task_type="password_setup", steps=None):
        execution = uuid.uuid4().hex
        source_id = uuid.uuid4().hex
        data = {} if steps is None else {"steps": steps}
        run_id = password_setup_service_scenario.make_owner_database_4(data, execution, self.account_id, self.email, source_id, task_type)
        lease = operations.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        return dict(email=self.email, account_id=self.account_id, purpose="manual", operation_run_id=run_id,
                    operation_execution_id=execution, operation_lease_token=lease,
                    attempt_id=None, registration_run_id=None, registration_execution_id=None)

    def end_owner(self):
        password_setup_service_scenario.end_owner_database_1(self.account_id, self.owner)

    def extra(self):
        return json.loads(account_record_fixtures.snapshot_account(self.account_id)["extra_json"])

    def prepare(self):
        return store.prepare_password_recovery(**self.owner, candidate_factory=lambda: "Candidate-pass-42",
                                               intent="password_add")

    def transition(self, cp, state, confirmation=None):
        return store.transition_password_recovery(cp.recovery_id, **self.owner, expected_version=cp.version,
                                                  state=state, confirmation=confirmation)


class PasswordSetupStoreTests(PasswordSetupStoreTestsCases1, PasswordSetupFixture, PostgresTestCase):
    def existing_password(self):
        account_record_fixtures.update_account(self.account_id, {
            "extra_json": json.dumps({"account_password": "Existing-pass-42", "preserved": 42}),
            "totp_secret": "fixture-totp-secret",
        })




















class PasswordSetupServiceTests(PasswordSetupServiceTestsCases1, PasswordSetupServiceTestsCases2, PasswordSetupServiceTestsCases3, PasswordSetupFixture, PostgresTestCase):
    def setUp(self):
        super().setUp()
        try:
            self.service = importlib.import_module("core.accounts.password_setup.service")
        except ModuleNotFoundError:
            self.fail("尚未实现纯协议补密码服务")

    def run_service(self, add, *, login=None, checkpoint=None, report=None, reuse=None, **routing):
        def authenticated(email, **kwargs):
            return kwargs["on_authenticated"]({"ok": True, "access_token": "fresh-token",
                "session": matching_session(email)}, object())
        with patch.object(self.service, "refresh_access_token", side_effect=login or authenticated), \
                patch.object(self.service, "add_password", side_effect=add), \
                patch.object(self.service, "try_reuse_session", return_value=nullcontext(reuse)), \
                patch.object(self.service, "cache_authenticated_session"):
            return self.service.run_protocol_password_setup(self.email, proxy=None, checkpoint=checkpoint, report=report,
                execution_fence={"run_id": self.owner["operation_run_id"],
                    "execution_id": self.owner["operation_execution_id"], "lease_token": self.owner["operation_lease_token"]},
                **routing)

    def reusable_session(self):
        return ({"ok": True, "access_token": "fresh-token", "session": matching_session(self.email),
                 "session_reused": True, "auth_method": "session_cookie", "password_auth_status": "skipped"}, object())
