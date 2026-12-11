"""独立注册回归拥有原执行许可、续租线程和事实上下文。"""

from core.registration import service
from core.storage import registration
from tests.support_legacy_release import install_legacy_release_fixture
from tests.support_pg import PostgresTestCase
from tests.support_runtime import standalone_owner_fixture


class ProtocolStandaloneCase(PostgresTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # 延续拆分前独立 CLI 测试的业务表建表顺序。
        registration.init()

    def setUp(self):
        super().setUp()
        self.enterContext(standalone_owner_fixture())
        self.email = f"standalone-{self._testMethodName}@example.test"
        self.original = service.registration_fact_context()
        for key in self.original:
            setattr(service._THREAD_CTX, key, None)
        self.addCleanup(self._restore_context)
        install_legacy_release_fixture(self)

    def _restore_context(self):
        for key, value in self.original.items():
            setattr(service._THREAD_CTX, key, value)

    def _save_password(self, state="started"):
        facts = service.registration_fact_context()
        registration.save_password_checkpoint(
            facts["attempt_id"], email=self.email, password="fixture-original-password",
            state=state, run_id=facts["run_id"], execution_id=facts["execution_id"],
        )
        return facts
