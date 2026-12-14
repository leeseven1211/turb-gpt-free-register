# -*- coding: utf-8 -*-
"""Team 窄读模型、集合归属与旧部署兼容的隔离回归。"""
from __future__ import annotations

import importlib
import importlib.util
from contextlib import contextmanager


from core.storage.teams import schema
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_reads_dbfacts1
from tests.storage_support import storage_reads_dbfacts1_more
from tests.storage_support import team_read_seed
from tests.teams.storage_reads_teamreadslegacytests_cases1 import TeamReadsLegacyTestsCases1
from tests.teams.storage_reads_teamstoragereadstests_cases1 import TeamStorageReadsTestsCases1
from tests.teams.storage_reads_teamstoragereadstests_cases2 import TeamStorageReadsTestsCases2


class _ReadModuleMixin:
    def load_reads(self):
        self.assertIsNotNone(
            importlib.util.find_spec("core.storage.teams.reads"),
            "Team 只读仓储尚未实现",
        )
        return importlib.import_module("core.storage.teams.reads")


class TeamReadsLegacyTests(TeamReadsLegacyTestsCases1, _ReadModuleMixin, PostgresTestCase):

    pass


class TeamStorageReadsTests(TeamStorageReadsTestsCases1, TeamStorageReadsTestsCases2, _ReadModuleMixin, PostgresTestCase):
    def setUp(self):
        self.reads = self.load_reads()
        schema.reset_ready()
        schema.init()
        self.accounts = team_registration_records.seed_accounts( [
            {"email": f"reader-{index}@example.test", "created_at": "2026-11-27",
             "updated_at": "2026-11-27", "archived": index == 0,
             **({"access_token": "测试私有AT", "chatgpt_session": '{"private":"测试Session"}'}
                if index == 2 else {})}
            for index in range(10)
        ])
        self.team = team_read_seed.create_workspace({
            "workspace_id": "workspace-first", "manager_account_id": self.accounts[0],
            "name": "第一团队", "role": "owner", "confirmed_member_count": 7,
            "pending_invite_count": 3, "last_sync_status": "success",
        })
        self.other = team_read_seed.create_workspace({
            "workspace_id": "workspace-second", "manager_account_id": self.accounts[1],
            "name": "第二团队", "display_name": "第二备注", "role": "admin",
        })


    def invitation(self, index, *, team=None, **values):
        return team_read_seed.create_invitation({
            "team_id": team or self.team, "target_key": f"account:{self.accounts[index]}",
            "account_id": self.accounts[index], "email_snapshot": f"reader-{index}@example.test",
            **values,
        })

    def member(self, index, *, team=None, state="joined", **values):
        return team_read_seed.create_member({
            "team_id": team or self.team, "identity_key": f"user:{index}",
            "account_id": self.accounts[index], "email": f"reader-{index}@example.test",
            "membership_state": state, **values,
        })
