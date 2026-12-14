"""Codex 授权以已确认成员关系选择目标，不依赖套餐标签或账号归档。"""
import json
import unittest
from unittest.mock import patch

from core.storage import accounts, postgres, records
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class CodexWorkspaceClassificationTests(unittest.TestCase):
    def test_workspace_failures_keep_specific_cause_and_short_label(self):
        from core.operations.error_labels import label_for_code
        from core.operations.errors import classify_task_error
        for suffix, label in (
            ("missing", "授权工作区缺失"), ("ambiguous", "授权工作区冲突"),
            ("mismatch", "授权工作区不符"), ("unconfirmed", "授权工作区待确认"),
        ):
            code = "codex_workspace_" + suffix
            with self.subTest(code=code):
                projection = classify_task_error(
                    "", task_type="codex_retry", task_status="failed",
                    result_summary={"cause_code": code, "error_category": "auth"},
                )
                self.assertEqual(projection["cause_code"], code)
                self.assertEqual(label_for_code("cause_code", code), label)


class CodexWorkspaceTargetTests(PostgresTestCase):
    def setUp(self):
        from core.storage.teams import schema
        records.init()
        schema.reset_ready()
        schema.init()
        self.account_id = other_records.create_account( {
            "email": "workspace-member@example.test", "plan_type": "free",
            "chatgpt_session": json.dumps({"account": {"id": "personal-first", "structure": "personal"}}),
        })
        self.manager_id = other_records.create_account( {
            "email": "workspace-owner@example.test", "archived": True,
        })
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {postgres.qualified('team_workspaces')}"
                "(workspace_id,name,manager_account_id) VALUES (%s,%s,%s) RETURNING id",
                ("team-second", "目标团队", self.manager_id),
            )
            self.team_id = cur.fetchone()[0]

    def join(self, account_id, *, state="joined", team_id=None, role="member"):
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {postgres.qualified('team_members')}"
                "(team_id,account_id,identity_key,role,membership_state,last_verified_at)"
                " VALUES (%s,%s,%s,%s,%s,now())",
                (team_id or self.team_id, account_id, str(account_id), role, state),
            )

    def target(self, account_id):
        from core.codex.workspace_target import resolve_workspace_target
        return resolve_workspace_target(accounts.get_account(account_id))

    def test_free_member_uses_joined_team_before_saved_personal_session(self):
        self.join(self.account_id)
        self.assertEqual(self.target(self.account_id), {
            "kind": "team", "workspace_id": "team-second",
            "team_id": str(self.team_id), "name": "目标团队",
        })

    def test_no_confirmed_membership_uses_personal_id(self):
        self.join(self.account_id, state="unconfirmed")
        self.assertEqual(self.target(self.account_id), {
            "kind": "personal", "workspace_id": "personal-first",
        })

    def test_archived_owner_uses_confirmed_team(self):
        self.join(self.manager_id, role="owner")
        self.assertEqual(self.target(self.manager_id)["workspace_id"], "team-second")

    def test_conflicting_memberships_are_classified_without_choosing_first(self):
        self.join(self.account_id)
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {postgres.qualified('team_workspaces')}"
                "(workspace_id,name,manager_account_id) VALUES (%s,%s,%s) RETURNING id",
                ("another-team", "另一团队", self.manager_id),
            )
            other_team = cur.fetchone()[0]
        self.join(self.account_id, team_id=other_team)
        with self.assertRaises(Exception) as caught:
            self.target(self.account_id)
        self.assertEqual(caught.exception.code, "codex_workspace_ambiguous")

    def test_missing_personal_session_keeps_explicit_personal_policy(self):
        with patch.object(accounts, "get_account_chatgpt_session", return_value=None):
            from core.codex.workspace_target import resolve_workspace_target
            target = resolve_workspace_target({"id": self.account_id})
        self.assertEqual(target, {"kind": "personal", "workspace_id": ""})

    def test_left_team_does_not_restore_stale_team_session_as_target(self):
        self.join(self.account_id, state="left")
        with patch.object(accounts, "get_account_chatgpt_session", return_value={
            "account": {"id": "old-team", "structure": "workspace"},
        }):
            target = self.target(self.account_id)
        self.assertEqual(target, {"kind": "personal", "workspace_id": ""})
