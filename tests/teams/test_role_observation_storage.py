"""成员角色回执及工作区核验信息使用隔离 PostgreSQL 保存。"""
from datetime import datetime, timedelta, timezone

from core.storage import postgres, records
from core.storage.teams import repository
from core.teams.errors import TeamError
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class TeamRoleObservationStorageTests(PostgresTestCase):
    def setUp(self):
        repository.init()
        self.accounts = other_records.seed_accounts( [
            {"email": "manager@example.test"},
            {"email": "member@example.test"},
        ])
        with repository.transaction() as conn:
            self.team = repository._one(conn, f"""
                INSERT INTO {repository.table('team_workspaces')}
                    (workspace_id,manager_account_id,role,confirmed_member_count,
                     last_sync_status,permissions)
                VALUES ('test-workspace',%s,'owner',5,'success',
                        '{{"can_manage":true}}'::jsonb) RETURNING *
            """, (self.accounts[0],))
            self.member = repository._one(conn, f"""
                INSERT INTO {repository.table('team_members')}
                    (team_id,identity_key,remote_user_id,account_id,role,membership_state)
                VALUES (%s,'user:test','remote-test',%s,'member','joined') RETURNING *
            """, (self.team["id"], self.accounts[1]))

    def apply_role(self, **changes):
        values = {
            "remote_user_id": "remote-test", "role": "owner",
            "manager_account_id": self.accounts[0], "manager_revision": 1,
            "workspace_id": "test-workspace",
            "checked_at": datetime.now(timezone.utc), "task_id": 101, "run_id": 102,
        }
        values.update(changes)
        return repository.apply_member_role_receipt(
            self.team["id"], self.member["id"], **values,
        )

    def test_role_receipt_updates_one_member_without_changing_team_snapshot(self):
        saved = self.apply_role()
        self.assertEqual(saved["role"], "owner")
        self.assertEqual(saved["last_task_id"], 101)
        self.assertEqual(saved["last_run_id"], 102)
        self.assertEqual(saved["execution_status"], "success")
        team = repository.get_team(self.team["id"])
        self.assertEqual(team["confirmed_member_count"], 5)
        self.assertEqual(team["last_sync_status"], "success")
        self.assertIsNone(team["last_synced_at"])
        self.assertIsNone(repository.get_member(self.team["id"] + 1, self.member["id"]))

    def test_changed_manager_and_newer_observation_preserve_existing_role(self):
        self.apply_role()
        saved = self.apply_role(role="admin", manager_revision=2)
        self.assertEqual(saved["role"], "owner")
        saved = self.apply_role(
            role="member", checked_at=datetime.now(timezone.utc) - timedelta(days=1),
        )
        self.assertEqual(saved["role"], "owner")

    def test_role_receipt_rejects_mismatched_remote_identity(self):
        with self.assertRaises(TeamError) as raised:
            self.apply_role(remote_user_id="another-user")
        self.assertEqual(raised.exception.code, "team_role_change_target_changed")

    def test_observation_merges_permission_fields_and_rejects_stale_manager(self):
        now = datetime.now(timezone.utc)
        available = {
            "status": "deactivated", "reason_code": "team_workspace_deactivated",
            "message": "工作区已停用", "checked_at": now.isoformat(),
            "checked_by_account_id": str(self.accounts[1]),
        }
        error = {
            "code": "account_deactivated", "message": "母号已停用",
            "stage": "manager_verify", "retryable": False,
        }
        repository.update_team_observation(
            self.team["id"], availability=available, last_sync_error=error,
            latest_sync_task={"task_id": "101", "run_id": "102", "status": "failed"},
            manager_revision=1,
        )
        team = repository.get_team(self.team["id"])
        self.assertTrue(team["permissions"]["can_manage"])
        self.assertEqual(team["permissions"]["availability"]["status"], "deactivated")
        repository.update_team_observation(
            self.team["id"], availability={**available, "status": "available"},
            last_sync_error=None, manager_revision=2,
        )
        team = repository.get_team(self.team["id"])
        self.assertEqual(team["permissions"]["availability"]["status"], "deactivated")
        self.assertEqual(team["permissions"]["last_sync_error"]["code"], "account_deactivated")

    def test_older_observation_does_not_overwrite_newer_availability(self):
        now = datetime.now(timezone.utc)
        repository.update_team_observation(
            self.team["id"], availability={
                "status": "available", "checked_at": now.isoformat(),
            }, manager_revision=1,
        )
        repository.update_team_observation(
            self.team["id"], availability={
                "status": "deactivated",
                "checked_at": (now - timedelta(hours=1)).isoformat(),
            }, manager_revision=1,
        )
        with postgres.connect() as conn:
            team = repository.get_team(self.team["id"], conn=conn)
        self.assertEqual(team["permissions"]["availability"]["status"], "available")

    def test_unverifiable_sync_after_members_leave_keeps_last_confirmed_deactivation(self):
        now = datetime.now(timezone.utc)
        confirmed = {
            "status": "deactivated", "reason_code": "team_workspace_deactivated",
            "message": "工作区已停用", "checked_at": now.isoformat(),
            "checked_by_account_id": str(self.accounts[1]),
        }
        repository.update_team_observation(self.team["id"], availability=confirmed, manager_revision=1)
        error = {"code": "account_deactivated", "message": "管理账号已停用",
                 "stage": "manager_verify", "retryable": False}
        task = {"task_id": "201", "run_id": "202", "status": "failed"}
        repository.update_team_observation(
            self.team["id"], availability={
                "status": "unknown", "checked_at": (now + timedelta(minutes=1)).isoformat(),
                "reason_code": "team_auth_required",
            }, last_sync_error=error, latest_sync_task=task, manager_revision=1,
        )
        saved = repository.get_team(self.team["id"])["permissions"]
        self.assertEqual(saved["availability"], confirmed)
        self.assertEqual(saved["last_sync_error"], error)
        self.assertEqual(saved["latest_sync_task"], task)
        repository.update_team_observation(
            self.team["id"], availability={
                "status": "unknown", "checked_at": (now + timedelta(seconds=30)).isoformat(),
            }, last_sync_error={"code": "team_auth_required"},
            latest_sync_task={"task_id": "101", "run_id": "102", "status": "failed"},
            manager_revision=1,
        )
        saved = repository.get_team(self.team["id"])["permissions"]
        self.assertEqual(saved["last_sync_error"], error)
        self.assertEqual(saved["latest_sync_task"], task)
        repository.update_team_observation(
            self.team["id"], availability={
                "status": "available", "checked_at": (now + timedelta(minutes=2)).isoformat(),
            }, last_sync_error=None, manager_revision=1,
        )
        saved = repository.get_team(self.team["id"])["permissions"]
        self.assertEqual(saved["availability"]["status"], "available")
        self.assertIsNone(saved["last_sync_error"])
