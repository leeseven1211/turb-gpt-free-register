"""Codex credential ownership stays anchored to the original task member."""
import base64
import json
import unittest
from unittest.mock import patch

from core import db
from core.codex import oauth
from core.codex.workspace_policy import CodexWorkspaceError, workspace_target_scope
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import integration_record_reads
from tests.storage_support import codex_compatibility, integration_lifecycle


def member_credential(email):
    claims = {
        "email": email,
        "https://api.openai.com/auth": {
            "chatgpt_account_id": "shared-team",
            "chatgpt_plan_type": "team",
        },
    }
    encoded = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    return {
        "type": "codex",
        "email": email,
        "account_id": "shared-team",
        "plan_type": "team",
        "id_token": f"e30.{encoded}.synthetic",
        "access_token": f"e30.{encoded}.synthetic",
    }


class CodexTaskMemberIdentityTests(unittest.TestCase):
    def test_embedded_callback_rejects_other_member_in_same_workspace_before_save(self):
        for source in ("cpa", "sub2"):
            with self.subTest(source=source), workspace_target_scope({
                "kind": "team", "workspace_id": "shared-team",
            }), patch.object(db, "save_codex_credential_record") as save:
                with self.assertRaises(CodexWorkspaceError) as caught:
                    oauth._remote_callback_result(
                        source=source, email="member-a@example.test",
                        callback_url="http://localhost:1455/auth/callback",
                        auth_url="https://auth.example.test", state="synthetic",
                        submit_payload={"auth_json": member_credential("member-b@example.test")},
                    )
                self.assertEqual("codex_workspace_mismatch", caught.exception.code)
                save.assert_not_called()

    def test_cpa_reconciliation_rejects_other_member_in_same_workspace_before_save(self):
        with workspace_target_scope({
            "kind": "team", "workspace_id": "shared-team",
        }), patch.object(
            oauth, "download_cpa_codex_auth_text",
            return_value=(json.dumps(member_credential("member-b@example.test")), "synthetic.json", {}),
        ), patch.object(db, "save_codex_credential_record") as save:
            with self.assertRaises(CodexWorkspaceError) as caught:
                oauth._confirm_cpa_credential_after_callback(
                    "member-a@example.test", {"captured": True, "fingerprint": "old"},
                )
            self.assertEqual("codex_workspace_mismatch", caught.exception.code)
            save.assert_not_called()

    def test_matching_member_callback_remains_confirmed_with_email_case_difference(self):
        with workspace_target_scope({
            "kind": "team", "workspace_id": "shared-team",
        }), patch.object(db, "save_codex_credential_record"), patch.object(oauth, "report_stage"):
            result = oauth._remote_callback_result(
                source="sub2", email="member-a@example.test",
                callback_url="http://localhost:1455/auth/callback",
                auth_url="https://auth.example.test", state="synthetic",
                submit_payload={"auth_json": member_credential("Member-A@example.test")},
            )
        self.assertEqual("success", result["status"])
        self.assertTrue(result["credential_confirmed"])


class CodexTaskMemberPersistenceTests(PostgresTestCase):
    def test_matching_member_reauthorization_preserves_existing_organization_mapping(self):
        integration_lifecycle.record_reset_ready()
        integration_lifecycle.record_init()
        old_filename = "codex-member-a@example.test-team.json"
        codex_compatibility.save_codex_credential_record(old_filename, member_credential("member-a@example.test"))
        before = integration_record_reads.find_codex_credential_by_filename( old_filename)
        other_records.update_codex_credential( before["id"], {
            "sub2api_account_id": 321,
            "sub2api_backend_identity": "synthetic-backend",
            "sub2_uploaded_count": 3,
        })
        with workspace_target_scope({
            "kind": "team", "workspace_id": "shared-team",
        }), patch.object(oauth, "report_stage"):
            result = oauth._remote_callback_result(
                source="sub2", email="member-a@example.test",
                callback_url="http://localhost:1455/auth/callback",
                auth_url="https://auth.example.test", state="synthetic",
                submit_payload={"auth_json": member_credential("Member-A@example.test")},
            )
        rows = integration_record_reads.all_codex_credentials()
        self.assertTrue(result["credential_confirmed"])
        self.assertEqual(1, len(rows))
        self.assertEqual(before["id"], rows[0]["id"])
        self.assertEqual(321, rows[0]["sub2api_account_id"])
        self.assertEqual("synthetic-backend", rows[0]["sub2api_backend_identity"])
        self.assertEqual(3, rows[0]["sub2_uploaded_count"])
