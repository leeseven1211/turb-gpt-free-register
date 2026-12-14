# -*- coding: utf-8 -*-
"""核对 Codex 名称来源、历史回填与列表投影。"""
import json
from unittest.mock import patch

import psycopg

from core import db
from core.storage import admin_repository, postgres, records
from core.storage.codex import listing
from core.storage.sub2api import credential_generation
from core.storage.teams import schema as team_schema
from tests.support_pg import PostgresTestCase


class CodexWorkspaceMetadataTests(PostgresTestCase):
    def setUp(self):
        records.reset_ready()
        records.init()

    def account(self, email, workspace, *, session_email=None, structure="personal", name="个人昵称"):
        session = {
            "account": {"id": workspace, "structure": structure},
            "user": {"email": session_email if session_email is not None else email, "name": name},
            "accessToken": "synthetic-session-token",
        }
        return records.insert_row(records.ACCOUNTS, {
            "email": email, "access_token": "synthetic-session-token",
            "chatgpt_session": json.dumps(session, ensure_ascii=False),
            "user_name": "本地姓名",
        })

    def credential(self, email, workspace, *, plan="plus"):
        return f"codex-{email}-{plan}.json", {
            "email": email, "account_id": workspace, "type": "codex",
            "access_token": "synthetic-access-token", "refresh_token": "synthetic-refresh-token",
        }

    def row(self, filename):
        return records.get_row_by(records.CODEX_CREDENTIALS, "filename", filename)

    def test_personal_name_comes_from_exact_session_and_list_reads_only_safe_data(self):
        email = "personal@example.test"
        self.account(email, "personal-workspace")
        filename, credential = self.credential(email, "personal-workspace")
        db.save_codex_credential_record(filename, credential)

        stored = self.row(filename)
        self.assertEqual("个人昵称", stored.get("workspace_name"))
        self.assertEqual("session_user_name", stored.get("name_source"))
        self.assertEqual(credential, stored["content"])
        execute = psycopg.Cursor.execute
        statements = []

        def observe(cursor, query, params=None, **kwargs):
            statements.append(str(query))
            return execute(cursor, query, params, **kwargs)

        with (
            patch.object(psycopg.Cursor, "execute", observe),
            patch.object(listing, "_codex_item", wraps=listing._codex_item) as project,
        ):
            result = admin_repository.list_codex(admin_repository.PageRequest())

        self.assertNotIn("content", project.call_args.args[0]["data"])
        self.assertNotIn("chatgpt_session", " ".join(statements))
        item, = result["accounts"]
        self.assertEqual("个人昵称", item.get("workspace_name"))
        self.assertNotIn("content", item)
        self.assertNotIn("name_source", item)
        self.assertNotIn("synthetic-", json.dumps(item))
        self.assertEqual("已保存", item["access_token_preview"])

    def test_personal_name_requires_matching_workspace_email_and_structure(self):
        cases = (
            ("workspace", "different-workspace", None, "personal", "源账号"),
            ("email", "saved-workspace-email", "someone-else@example.test", "personal", "源账号"),
            ("structure", "saved-workspace-structure", None, "workspace", "源账号"),
            ("missing", "saved-workspace-missing", None, "personal", None),
        )
        for case, session_workspace, session_email, structure, name in cases:
            with self.subTest(case=case):
                email = f"{case}@example.test"
                self.account(email, session_workspace, session_email=session_email, structure=structure, name=name)
                filename, credential = self.credential(email, f"saved-workspace-{case}", plan="free")
                db.save_codex_credential_record(filename, credential)
                self.assertIsNone(self.row(filename).get("workspace_name"))
        result = admin_repository.list_codex(admin_repository.PageRequest())
        self.assertEqual([None] * len(cases), [row.get("workspace_name") for row in result["accounts"]])

    def test_personal_name_matches_normalized_session_email(self):
        email = "person@example.test"
        self.account(email, "personal-workspace", session_email="  PERSON@Example.Test  ")
        filename, credential = self.credential(email, "personal-workspace", plan="free")
        db.save_codex_credential_record(filename, {**credential, "email": "  Person@Example.Test  "})
        self.assertEqual("个人昵称", self.row(filename).get("workspace_name"))

    def test_team_name_uses_exact_remote_workspace_and_skips_local_display_name(self):
        email = "team@example.test"
        manager = self.account(email, "personal-workspace")
        team_schema.init()
        table = postgres.qualified("team_workspaces")
        with records.transaction() as conn, conn.cursor() as cur:
            cur.execute(
                f"INSERT INTO {table} (workspace_id, manager_account_id, name, display_name) "
                "VALUES (%s, %s, %s, %s), (%s, %s, %s, %s)",
                ("known-team", manager, "远端团队名称", "本地备注",
                 "missing-team-name", manager, None, "仅有本地备注"),
            )
        for workspace, member_email, name, source in (
            ("known-team", email, "远端团队名称", "team_workspace_name"),
            ("missing-team-name", "blank@example.test", None, None),
            ("personal-workspace", "mismatch@example.test", None, None),
        ):
            with self.subTest(workspace=workspace):
                filename, credential = self.credential(member_email, workspace, plan="team")
                db.save_codex_credential_record(filename, credential)
                stored = self.row(filename)
                self.assertEqual(name, stored.get("workspace_name"))
                self.assertEqual(source, stored.get("name_source"))

    def test_same_identity_token_refresh_keeps_previously_resolved_name(self):
        email = "refresh@example.test"
        account_id = self.account(email, "personal-workspace")
        filename, credential = self.credential(email, "personal-workspace", plan="free")
        db.save_codex_credential_record(filename, credential)
        records.patch_row(records.ACCOUNTS, account_id, {"chatgpt_session": None})
        updated = {**credential, "access_token": "synthetic-new-access-token"}
        db.write_codex_credential(filename, updated)
        self.assertEqual("个人昵称", self.row(filename).get("workspace_name"))
        self.assertEqual(updated, self.row(filename)["content"])

    def test_reauthorization_to_different_email_drops_previous_display_name(self):
        email = "before-rename@example.test"
        self.account(email, "personal-workspace")
        filename, credential = self.credential(email, "personal-workspace")
        db.save_codex_credential_record(filename, credential)
        old_id = self.row(filename)["id"]
        new_filename, new_credential = self.credential("after-rename@example.test", "personal-workspace")
        db.save_codex_credential_record(new_filename, new_credential)
        new = self.row(new_filename)
        self.assertEqual(old_id, new["id"])
        self.assertIsNone(new.get("workspace_name"))
        self.assertIsNone(new.get("name_source"))

    def test_bounded_backfill_updates_metadata_only_and_is_idempotent(self):
        # 直接插入历史行，避免经过自动补名称的新保存入口。
        email = "backfill@example.test"
        self.account(email, "personal-workspace", name="历史昵称")
        filename, credential = self.credential(email, "personal-workspace", plan="free")
        row_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": filename, "email": email, "account_id": "personal-workspace",
            "plan": "free", "content": credential, "updated_at": "2026-12-01T00:00:00+00:00",
            "sub2api_account_id": 123,
        })
        other_filename, other = self.credential("missing@example.test", "missing-workspace", plan="free")
        other_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": other_filename, "email": other["email"], "account_id": other["account_id"],
            "plan": "free", "content": other,
        })
        before = self.row(filename)
        from core.storage.codex import workspace_metadata

        first = workspace_metadata.refresh_codex_workspace_metadata(batch_size=1)
        self.assertEqual({"scanned": 1, "updated": 1, "skipped": 0, "skipped_busy": 0, "unchanged": 0, "last_id": row_id}, first)
        after = self.row(filename)
        self.assertEqual({**before, "workspace_name": "历史昵称", "name_source": "session_user_name"}, after)
        self.assertEqual(credential_generation(before["content"]), credential_generation(after["content"]))
        next_batch = workspace_metadata.refresh_codex_workspace_metadata(after_id=first["last_id"], batch_size=1)
        self.assertEqual({"scanned": 1, "updated": 0, "skipped": 1, "skipped_busy": 0, "unchanged": 0, "last_id": other_id}, next_batch)
        self.assertIsNone(self.row(other_filename).get("workspace_name"))
        self.assertEqual(0, workspace_metadata.refresh_codex_workspace_metadata()["updated"])

    def test_backfill_does_not_change_row_version_before_refresh_settlement(self):
        from core.codex.token_refresh_service import REQUEST_PENDING, apply_settlement_marker
        from core.storage.codex.workspace_metadata import refresh_codex_workspace_metadata

        email = "settlement@example.test"
        self.account(email, "personal-workspace")
        filename, credential = self.credential(email, "personal-workspace", plan="free")
        row_id = records.insert_row(records.CODEX_CREDENTIALS, {
            "filename": filename, "email": email, "account_id": "personal-workspace", "plan": "free",
            "content": credential, "mtime": "2026-12-10T08:00:00Z", "oauth_refresh_error": REQUEST_PENDING,
            "oauth_refresh_settlement_state": "pending", "oauth_refresh_settlement_run_id": 42,
            "oauth_refresh_settlement_version": "synthetic-refresh-marker",
        })
        stamped = records.get_row(records.CODEX_CREDENTIALS, row_id, include_version=True)
        obligation = {
            "filename": filename, "credential_id": row_id, "run_id": 42,
            "marker_version": "synthetic-refresh-marker", "expected_record_version": stamped["__record_version"],
            "expected_mtime": stamped["mtime"],
        }

        skipped = refresh_codex_workspace_metadata()
        self.assertEqual(stamped, records.get_row(records.CODEX_CREDENTIALS, row_id, include_version=True))
        self.assertEqual(1, skipped["skipped_busy"])
        self.assertEqual(row_id, skipped["last_id"])
        self.assertTrue(apply_settlement_marker(obligation))
        self.assertEqual(1, refresh_codex_workspace_metadata()["updated"])
        self.assertEqual("个人昵称", self.row(filename)["workspace_name"])
