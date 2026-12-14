"""结算恢复测试的隔离数据库取证夹具。"""
from __future__ import annotations
from tests.storage_support import internal_projection_commands as projection_commands
from core.storage.operations import permits, recovery
from tests.support_pg import PostgresTestCase
from core.storage.operations import store
from tests.storage_support import operations_recovery_facts as fixture


class RecoveryPostgresFixture(PostgresTestCase):
    def setUp(self):
        store.reset_ready()
        store.init()
        self.domain = permits._settlement_domain()
        projection_commands.reset_recovery_cursor(self.domain.domain_id)

    def _claim_dead(self, *, age=901, resource=False, remote=False, task=None):
        return fixture.claim_dead(self.domain, age=age, resource=resource, remote=remote, task=task)

    def _facts(self, ticket):
        return fixture.recovery_facts(self.domain, ticket)

    def _admit_account_task(self, task):
        return fixture.admit_account_task(task)
