"""按场景拆分的回归用例；由原测试类组合并收集。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from core.storage.teams import repository as store
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import storage_member_leave_dbfacts1


class TeamMemberLeaveStorageTestsCases2:
    def test_manager_selection_waits_for_that_members_active_leave(self):
        from core import account_task_store
        from core.storage.operations import store as operations

        with patch.object(account_task_store, "_SCHEMA", self.schema), \
                patch.object(account_task_store, "_READY_KEY", ""):
            account_task_store.init()
            operations.reset_ready()
            operations.init()
            leaving = operations.create_runtime_task(
                task_type="team_member_leave", account_id=self.accounts[1],
                email="leave-1@example.test", team_id=self.team["id"],
                source_system="team_management", data={"identity_child": True},
            )
        probe = store.create_probe(manager_account_id=self.accounts[1])
        probe = store.update_probe(
            probe["id"], status="success", stage="complete",
            workspaces=[{"workspace_id": self.team["workspace_id"], "workspace_type": "team",
                         "role": "owner", "can_manage": True, "capabilities": {}}],
        )
        with self.assertRaises(store.TeamError) as caught:
            store.patch_team(
                self.team["id"], expected_revision=self.team["revision"],
                changes={"manager_account_id": self.accounts[1]},
                probe_id=probe["id"], probe_revision=probe["revision"],
            )
        self.assertEqual("team_member_leave_in_progress", caught.exception.code)
        storage_member_leave_dbfacts1.facts_manager_selection_waits_for_that_members_active_leave_9(leaving)
        changed = store.patch_team(
            self.team["id"], expected_revision=self.team["revision"],
            changes={"manager_account_id": self.accounts[1]},
            probe_id=probe["id"], probe_revision=probe["revision"],
        )
        self.assertEqual(self.accounts[1], changed["manager_account_id"])
