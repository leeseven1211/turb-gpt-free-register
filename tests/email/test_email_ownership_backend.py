# -*- coding: utf-8 -*-
"""邮箱完整地址归属、历史分类与删除保护的后端契约。"""
from __future__ import annotations

import json
import uuid


from core.storage.email import bulk_mutations, local_imports
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import email_ownership_backend_facts as db_facts
from tests.storage_support import email_queries, email_inventory_fixtures


from tests.storage_support import email_business_actions, email_lifecycle

from tests.storage_support import email_admin_reads

class EmailOwnershipBackendTests(PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        email_lifecycle.reset_registration()
        email_lifecycle.initialize_registration()

    def pool(self, email, *, source="outlook", status="used", **fields):
        row_id = email_inventory_fixtures.create_mailbox(source, {
            "email": email,
            "status": status,
            "used_at": None if status == "available" else "2026-11-01T00:00:00",
            **fields,
        })
        return email_inventory_fixtures.snapshot_mailbox(source, row_id)

    def attempt(self, *, email, snapshot, account_id=None, checkpoint="failed"):
        return db_facts.attempt_facts(account_id, checkpoint, email, snapshot)

    def test_stale_pool_account_id_does_not_bind_another_email(self):
        account_id = other_records.create_account( {"email": "other@example.test"})
        row = self.pool("owned@example.test", registered_account_id=account_id)

        result = email_admin_reads.list_pool(page=1, page_size=20, filters={"source": "outlook"})
        item = next(item for item in result["items"] if item["email"] == row["email"])

        self.assertIsNone(item["registered_account_id"])
        self.assertEqual("used_unbound", item["usage_state"])

    def test_attempt_retry_success_belongs_only_to_current_attempt_email(self):
        old = self.pool("old@example.test")
        new = self.pool("new@example.test")
        account_id = other_records.create_account( {
            "email": new["email"],
            "access_token": "fixture-token",
            "extra_json": json.dumps({"registration_checkpoint": "registered"}),
        })
        self.attempt(email=new["email"], snapshot=old["email"], account_id=account_id, checkpoint="completed")

        result = email_admin_reads.list_pool(page=1, page_size=20, filters={"source": "outlook"})
        items = {item["email"]: item for item in result["items"]}

        self.assertEqual("used_unbound", items[old["email"]]["usage_state"])
        self.assertEqual("bound", items[new["email"]]["usage_state"])
        self.assertEqual(account_id, items[new["email"]]["registered_account_id"])

    def test_existing_candidate_account_protects_delete_but_deleted_account_does_not(self):
        candidate = self.pool("candidate@example.test", status="available")
        candidate_account = other_records.create_account( {"email": candidate["email"]})
        other_records.update_outlook_mailbox( candidate["id"], {"registered_account_id": candidate_account})

        self.assertFalse(local_imports.delete_butler_email(candidate["email"]))
        self.assertFalse(email_business_actions.delete_pool_emails("outlook", [candidate["email"]])["deleted"])
        skipped = email_business_actions.delete_pool_emails("outlook", [candidate["email"]])["skipped"]
        self.assertEqual("email_account_linked", skipped[0]["reason_code"])
        bulk = bulk_mutations.delete_many([f"outlook:{candidate['email']}"])
        self.assertEqual("email_account_linked", bulk[0].reason_code)

        completed = self.pool(
            "deleted-account@example.test", source="email_butler", status="used"
        )
        completed_account = other_records.create_account( {
            "email": completed["email"],
            "access_token": "fixture-token",
        })
        self.attempt(email=completed["email"], snapshot=completed["email"],
                     account_id=completed_account, checkpoint="completed")
        self.assertTrue(email_business_actions.delete_account(acc_id=completed_account))
        self.assertTrue(local_imports.delete_butler_email(completed["email"]))
        self.assertEqual("tombstone", other_records.snapshot_butler_mailbox(
             completed["id"]
        )["status"])
        status = email_queries.email_service_sync_by_event_key(f"return:email_butler:{completed['id']}")
        self.assertEqual("local_only", status["state"])
        self.assertEqual("registration_confirmed", status["error_code"])
