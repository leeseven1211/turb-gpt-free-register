"""清理已废账号沿用列表范围，并保留邮箱池和任务审计。"""
from unittest.mock import patch

from core.storage import postgres, records
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


class AccountCleanupStorageTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict("os.environ", {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        records.init()

    def account(self, index, **changes):
        return record_fixtures.create_account({
            "email": f"cleanup-{index}@example.test", **changes,
        })

    def test_plus_and_archive_scope_only_remove_matching_deactivated_accounts(self):
        from core.storage.accounts import cleanup

        plus = self.account(1, current_plan_type="plus", account_status="deactivated")
        archived_plus = self.account(2, plan_type="chatgpt_plus", archived=True, account_status="deactivated")
        free = self.account(3, current_plan_type="free", account_status="deactivated")
        archived_free = self.account(4, archived=True, account_status="deactivated")
        healthy = self.account(5, current_plan_type="plus")
        self.assertEqual(1, cleanup.delete_deactivated("only", plus_scope="non_plus"))
        self.assertIsNone(record_fixtures.snapshot_account(archived_free))
        self.assertEqual(2, cleanup.delete_deactivated("all", plus_scope="plus"))
        for account_id in (plus, archived_plus):
            self.assertIsNone(record_fixtures.snapshot_account(account_id))
        for account_id in (free, healthy):
            self.assertIsNotNone(record_fixtures.snapshot_account(account_id))

    def test_team_and_non_team_views_keep_email_matched_members_in_their_scope(self):
        from core.storage.accounts import cleanup
        from core.storage.teams import schema

        free = self.account(1, current_plan_type="free", account_status="deactivated")
        member = self.account(2, current_plan_type="free", account_status="deactivated")
        archived_member = self.account(3, archived=True, account_status="deactivated")
        plus = self.account(4, current_plan_type="plus", account_status="deactivated")
        manager = self.account(5, archived=True)
        schema.init()
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"""INSERT INTO {postgres.qualified('team_workspaces')}
                (workspace_id,name,manager_account_id) VALUES ('cleanup-team','清理范围测试',%s)
                RETURNING id""", (manager,))
            team_id = cur.fetchone()[0]
            for index in (2, 3):
                email = f"cleanup-{index}@example.test"
                cur.execute(f"""INSERT INTO {postgres.qualified('team_members')}
                    (team_id,identity_key,email,role,membership_state,last_verified_at)
                    VALUES (%s,%s,%s,'member','joined',now())""", (team_id, f"email:{email}", email))
        self.assertEqual(1, cleanup.delete_deactivated("0", plus_scope="non_plus", team_scope="non_team"))
        self.assertIsNone(record_fixtures.snapshot_account(free))
        for account_id in (member, archived_member, plus):
            self.assertIsNotNone(record_fixtures.snapshot_account(account_id))
        self.assertEqual(2, cleanup.delete_deactivated("all", team_scope="team"))
        self.assertEqual(1, cleanup.delete_deactivated("0"))
        self.assertEqual([manager], [row["id"] for row in records.list_rows(records.ACCOUNTS)])

    def test_cleanup_preserves_generic_task_history_and_ignores_healthy_accounts(self):
        from core.storage.accounts import cleanup

        deactivated = self.account(1)
        archived = self.account(2, archived=True, live_check_status="deactivated")
        healthy = self.account(3)
        mailbox = record_fixtures.create_outlook_mailbox({"email": "cleanup-1@example.test", "status": "used"})
        operation.reset_ready()
        operation.init()
        task = operation.create_runtime_task(task_type="plan_check", account_id=deactivated,
            email="cleanup-1@example.test")
        record_fixtures.update_account(deactivated, {"account_status": "deactivated"})
        self.assertEqual(1, cleanup.delete_deactivated("0"))
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT task_uuid,status,account_id FROM {postgres.qualified('operation_tasks')} WHERE id=%s",
                (task["id"],))
            self.assertEqual((task["task_uuid"], "queued", deactivated), tuple(cur.fetchone()))
            for table in ("operation_runs", "operation_events"):
                cur.execute(f"SELECT count(*) FROM {postgres.qualified(table)} WHERE task_id=%s", (task["id"],))
                self.assertEqual(1, cur.fetchone()[0])
        self.assertIsNotNone(record_fixtures.snapshot_account(archived))
        self.assertEqual(1, cleanup.delete_deactivated("only"))
        self.assertEqual(0, cleanup.delete_deactivated("all"))
        self.assertIsNotNone(record_fixtures.snapshot_account(healthy))
        self.assertEqual("used", record_fixtures.snapshot_outlook_mailbox(mailbox)["status"])

    def test_invalid_scope_is_rejected_before_deleting_accounts(self):
        from core.storage.accounts import cleanup

        account_id = self.account(1, account_status="deactivated")
        for scope in (None, True, "bad"):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                cleanup.delete_deactivated(scope)
        for field in ("plus_scope", "team_scope"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                cleanup.delete_deactivated("all", **{field: "unknown"})
        self.assertIsNotNone(record_fixtures.snapshot_account(account_id))
