# -*- coding: utf-8 -*-
"""Team 仓储事务、归属和容量的隔离回归。"""
from __future__ import annotations

import importlib
import importlib.util
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier, local
from types import SimpleNamespace
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_repository_dbfacts1
from tests.teams.storage_repository_teamrepositorytests_cases1 import TeamRepositoryTestsCases1
from tests.teams.storage_repository_teamrepositorytests_cases2 import TeamRepositoryTestsCases2
from tests.teams.storage_repository_teamrepositorytests_cases3 import TeamRepositoryTestsCases3
from tests.teams.storage_repository_teamrepositorytests_cases4 import TeamRepositoryTestsCases4


class TeamRepositoryTests(TeamRepositoryTestsCases1, TeamRepositoryTestsCases2, TeamRepositoryTestsCases3, TeamRepositoryTestsCases4, PostgresTestCase):
    def setUp(self):
        try:
            spec = importlib.util.find_spec("core.storage.teams.repository")
        except ModuleNotFoundError:
            spec = None
        self.assertIsNotNone(
            spec,
            "Team 仓储尚未实现",
        )
        self.store = importlib.import_module("core.storage.teams.repository")
        self.store.init()
        self.accounts = team_registration_records.seed_accounts( [
            {"email": f"person-{index}@example.test", "password": "test-only",
             "created_at": "2026-11-27", "updated_at": "2026-11-27"}
            for index in range(8)
        ])

    def bind(self, index=0, workspace="workspace-a", limit=5):
        probe = self.store.create_probe(manager_account_id=self.accounts[index])
        probe = self.store.update_probe(
            probe["id"], status="success", stage="complete",
            workspaces=[{
                "workspace_id": workspace, "workspace_type": "team", "name": workspace,
                "role": "owner", "can_manage": True,
                "capabilities": {"read_members": True, "read_invitations": True, "invite_members": True},
                "purchased_seats": None,
            }],
        )
        return self.store.bind_team(
            manager_account_id=self.accounts[index], workspace_id=workspace,
            probe_id=probe["id"], probe_revision=probe["revision"],
            planned_member_limit=limit,
        )["team"]

    def joined_snapshot(self, team, *, seats=3, extra_members=None, invitations=None):
        return self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"],
            manager_account_id=team["manager_account_id"], manager_revision=team["manager_revision"],
            members=[{
                "remote_user_id": "owner", "email": "person-0@example.test",
                "account_id": self.accounts[0], "role": "owner", "membership_state": "joined",
            }] + list(extra_members or []),
            invitations=list(invitations or []), purchased_seats=seats,
            members_complete=True, invitations_complete=True,
        )

    def request(self, team, index=2):
        return self.store.create_join_request(
            team["id"], targets=[{"account_id": self.accounts[index],
                                 "email_snapshot": f"person-{index}@example.test"}],
        )

    def accept(self, team, index=2):
        request = self.request(team, index)
        return self.store.accept_join_item(team["id"], request["id"], 0)

    def sync_members(self, team, members, *, complete=False, at=None):
        self.store.apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=team["manager_account_id"],
            manager_revision=team["manager_revision"], members=members, members_complete=complete,
            invitations_complete=False, observed_at=at,
        )
