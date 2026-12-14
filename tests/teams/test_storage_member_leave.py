"""成员自退确认后的本地关系释放，使用独立 PostgreSQL schema。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from core.storage.teams import repository as store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_member_leave_dbfacts1
from tests.teams.storage_member_leave_teammemberleavestoragetests_cases1 import TeamMemberLeaveStorageTestsCases1
from tests.teams.storage_member_leave_teammemberleavestoragetests_cases2 import TeamMemberLeaveStorageTestsCases2


class TeamMemberLeaveStorageTests(TeamMemberLeaveStorageTestsCases1, TeamMemberLeaveStorageTestsCases2, PostgresTestCase):
    def setUp(self):
        store.init()
        self.accounts = team_registration_records.seed_accounts( [
            {"email": f"leave-{index}@example.test"} for index in range(5)
        ])
        self.team = self.bind(0, "workspace-leave")
        self.at = datetime.now(timezone.utc)
        store.apply_sync_snapshot(
            self.team["id"], workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"],
            members=[{
                "remote_user_id": "leaving-user", "account_id": self.accounts[1],
                "email": "leave-1@example.test", "role": "member",
            }], members_complete=True, invitations_complete=True,
            observed_at=self.at,
        )
        self.member = store.list_members(self.team["id"], {})["items"][0]
        self.checked = self.at + timedelta(seconds=10)

    def bind(self, manager_index, workspace):
        probe = store.create_probe(manager_account_id=self.accounts[manager_index])
        probe = store.update_probe(
            probe["id"], status="success", stage="complete",
            workspaces=[{
                "workspace_id": workspace, "workspace_type": "team", "role": "owner",
                "can_manage": True, "capabilities": {},
            }],
        )
        return store.bind_team(
            manager_account_id=self.accounts[manager_index], workspace_id=workspace,
            probe_id=probe["id"], probe_revision=probe["revision"],
            planned_member_limit=5,
        )["team"]

    def invitation(self, *, state="accepted", execution="success", at=None, linked=True):
        return storage_member_leave_dbfacts1.facts_invitation_1(at, execution, self.accounts, self.at, self.team, linked, state)

    def apply(self, **changes):
        arguments = {
            "account_id": self.accounts[1], "remote_user_id": "leaving-user",
            "workspace_id": self.team["workspace_id"], "checked_at": self.checked,
            "task_id": 123, "run_id": 456,
        }
        return store.apply_member_leave_receipt(
            self.team["id"], self.member["id"], **{**arguments, **changes},
        )

    def owner(self):
        return storage_member_leave_dbfacts1.facts_owner_2(self.accounts)

    def save_leave_receipt(self):
        return store.save_execution_receipt(
            self.team["id"], request_key="confirmed-leave", workspace_id=self.team["workspace_id"],
            manager_account_id=self.team["manager_account_id"],
            manager_revision=self.team["manager_revision"], execution_fence=456, kind="member_leave",
            facts={"actor_account_id": self.accounts[1], "member_id": self.member["id"],
                   "remote_user_id": "leaving-user", "checked_at": self.checked, "verified": True},
        )
