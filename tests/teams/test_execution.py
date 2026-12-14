"""Team 编排使用真实持久任务边界的隔离回归。"""
from __future__ import annotations

import importlib
from contextlib import ExitStack
from unittest.mock import patch

from core import account_task_store
from core.teams import execution_common
from core.operations import task_gateway
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import execution_dbfacts1
from tests.teams.execution_teamexecutiontests_cases1 import TeamExecutionTestsCases1
from tests.teams.execution_teamexecutiontests_cases2 import TeamExecutionTestsCases2
from tests.teams.execution_remote_fixture import _Remote


class TeamExecutionTests(TeamExecutionTestsCases1, TeamExecutionTestsCases2, PostgresTestCase):
    def setUp(self):
        try:
            self.execution = importlib.import_module("core.teams.execution")
        except ModuleNotFoundError:
            self.fail("Team 持久执行编排尚未实现")
        from core.storage.teams import repository

        self.store = repository
        self.resources = ExitStack()
        self.addCleanup(self.resources.close)
        self.resources.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.resources.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        operations.reset_ready()
        operations.init()
        self.store.init()
        self.execution.register_handlers()
        self.fixture = install_native_settlement_fixture(self)
        self.addCleanup(self.fixture.close)
        self.accounts = team_registration_records.seed_accounts( [
            {"email": f"execution-{index}@example.test", "password": "test-only-password"}
            for index in range(4)
        ])

    def tearDown(self):
        self.fixture.close()
        for task_type in self.execution.TASK_TYPES:
            task_gateway.unregister_operation_handler(task_type)

    def bind(self):
        probe = self.store.create_probe(manager_account_id=self.accounts[0])
        probe = self.store.update_probe(
            probe["id"], status="success", stage="complete",
            workspaces=[{
                "workspace_id": "workspace-execution", "workspace_type": "team",
                "name": "执行团队", "role": "owner", "can_manage": True,
                "capabilities": {"read_members": True, "read_invitations": True, "invite_members": True},
                "purchased_seats": 3,
            }],
        )
        return self.store.bind_team(
            manager_account_id=self.accounts[0], workspace_id="workspace-execution",
            probe_id=probe["id"], probe_revision=probe["revision"], planned_member_limit=3,
        )["team"]

    def run_task(self, task_type, run_id):
        result = task_gateway._execute_operation_handler(task_type, int(run_id))
        matches = [entry for entry in self.fixture.contexts.values()
                   if int(entry.claimed_run["id"]) == int(run_id)]
        if matches:
            self.fixture.wait_for_execution_released(matches[-1])
        return result

    def run_identity(self, kind, submission):
        self.run_task(kind, submission["run_id"])
        child = self.child(submission["task_id"], kind)
        self.run_task(kind, child["last_run_id"])
        self.ready(submission["run_id"])
        return self.run_task(kind, submission["run_id"])


    def interrupt(self, run_id):
        execution_dbfacts1.facts_interrupt_14(run_id)

    def ready(self, run_id):
        execution_dbfacts1.facts_ready_15(run_id)

    def child(self, parent_task_id, task_type):
        return execution_dbfacts1.latest_child(parent_task_id, task_type)
