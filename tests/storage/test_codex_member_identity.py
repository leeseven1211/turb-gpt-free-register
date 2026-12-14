"""Shared workspaces keep one Codex credential per member."""

import base64
import json
from concurrent.futures import ThreadPoolExecutor

from core import db
from core.storage import records
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import record_reads
from tests.storage_support import codex_member_identity_row_facts1


def _jwt(plan):
    payload = {"https://api.openai.com/auth": {"chatgpt_plan_type": plan}}
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJub25lIn0.{encoded}.synthetic"


class CodexMemberIdentityTests(PostgresTestCase):
    def setUp(self):
        records.reset_ready()
        codex_member_identity_row_facts1.setUp_init_1()

    def test_workspace_members_do_not_overwrite_each_other_for_known_plan_sources(self):
        cases = (
            ("team", {}),
            ("enterprise", {}),
            ("", {"plan_type": "team"}),
            ("", {"id_token": _jwt("team")}),
            ("", {"access_token": _jwt("enterprise")}),
        )
        for index, (plan, extra) in enumerate(cases):
            with self.subTest(plan=plan, source=tuple(extra)):
                workspace = f"shared-workspace-{index}"
                for member in ("first", "second"):
                    email = f"{member}-{index}@example.test"
                    suffix = f"-{plan}" if plan else ""
                    db.save_codex_credential_record(
                        f"codex-{email}{suffix}.json",
                        {
                            "type": "codex",
                            "email": email,
                            "account_id": workspace,
                            "access_token": f"synthetic-{member}",
                            **extra,
                        },
                    )
                rows = codex_member_identity_row_facts1.workspace_members_do_not_overwrite_each_other_for_known_plan_sources_list_rows_2(
                    (workspace,)
                )
                self.assertEqual(2, len(rows))
                self.assertEqual(
                    {f"first-{index}@example.test", f"second-{index}@example.test"},
                    {row["email"] for row in rows},
                )

    def test_team_reauthorization_normalizes_email_and_retains_member_receipts(self):
        filename = "codex-Member@example.test-team.json"
        content = {
            "type": "codex",
            "email": "Member@example.test",
            "account_id": "shared-workspace",
            "access_token": "synthetic-old",
        }
        db.save_codex_credential_record(filename, content)
        old = record_reads.find_codex_credential_by_filename(filename)
        record_fixtures.update_codex_credential(
            old["id"],
            {
                "sub2_uploaded_count": 2,
                "sub2api_account_id": 123,
            },
        )
        new_filename = "codex-member@example.test-team.json"
        db.save_codex_credential_record(
            new_filename,
            {
                **content,
                "email": "  member@example.test  ",
                "access_token": "synthetic-new",
            },
        )
        rows = record_reads.all_codex_credentials()
        self.assertEqual(1, len(rows))
        self.assertEqual(old["id"], rows[0]["id"])
        self.assertEqual(new_filename, rows[0]["filename"])
        self.assertEqual("synthetic-new", rows[0]["content"]["access_token"])
        self.assertEqual(2, rows[0]["sub2_uploaded_count"])
        self.assertEqual(123, rows[0]["sub2api_account_id"])

    def test_concurrent_team_authorizations_keep_both_members_and_merge_case_variants(self):
        def save(index):
            email = ("First", "first", "Second", "second")[index % 4] + "@example.test"
            db.save_codex_credential_record(
                f"codex-{email}-team.json",
                {
                    "type": "codex",
                    "email": email,
                    "account_id": "concurrent-workspace",
                    "access_token": f"synthetic-{index}",
                },
            )

        with ThreadPoolExecutor(max_workers=4) as executor:
            list(executor.map(save, range(8)))
        rows = record_reads.all_codex_credentials()
        self.assertEqual(2, len(rows))
        self.assertEqual(
            {"first@example.test", "second@example.test"},
            {row["email"].lower() for row in rows},
        )

    def test_personal_account_reauthorization_keeps_existing_rename_identity(self):
        for plan in ("free", "plus", "pro"):
            with self.subTest(plan=plan):
                account_id = f"personal-{plan}"
                old_filename = f"codex-old-{plan}@example.test-{plan}.json"
                db.save_codex_credential_record(
                    old_filename,
                    {
                        "email": f"old-{plan}@example.test",
                        "account_id": account_id,
                        "access_token": "synthetic-old",
                    },
                )
                old = record_reads.find_codex_credential_by_filename(old_filename)
                new_filename = f"codex-new-{plan}@example.test-{plan}.json"
                db.save_codex_credential_record(
                    new_filename,
                    {
                        "email": f"new-{plan}@example.test",
                        "account_id": account_id,
                        "access_token": "synthetic-new",
                    },
                )
                rows = codex_member_identity_row_facts1.personal_account_reauthorization_keeps_existing_rename_identity_list_rows_3(
                    (account_id,)
                )
                self.assertEqual(1, len(rows))
                self.assertEqual(old["id"], rows[0]["id"])
                self.assertEqual(new_filename, rows[0]["filename"])
