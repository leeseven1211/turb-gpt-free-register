"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
from copy import deepcopy
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask
import pytest
from core.teams import execution_common
from core.operations import task_gateway
from core.storage.operations import store as operations
from core.teams import service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import member_roles_dbfacts1
from tests.teams.member_roles_remote_fixture import _RoleRemote


class TeamMemberRoleTestsCases2:
    def test_cancelled_parent_cannot_create_following_role_child(self):
        team, members = self.team_members()
        submission = self.submit(team, [members["external-one"], members["external-two"]])
        self.execution.cancel_task(operations.get_task(int(submission["task_id"])))
        self.assertEqual("cancelled", operations.get_run(int(submission["run_id"]))["status"])
        observed_5_1 = member_roles_dbfacts1.facts_cancelled_parent_cannot_create_following_role_child_5(submission)
        self.assertEqual(0, observed_5_1)
