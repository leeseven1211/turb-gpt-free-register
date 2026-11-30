# -*- coding: utf-8 -*-
"""邮箱完整地址归属、历史分类与删除保护的后端契约。"""
from __future__ import annotations

import json
import uuid

from core import db
from core.storage import admin_repository, records as store, registration
from core.storage.email import bulk_mutations, local_imports
from tests.support_pg import PostgresTestCase


class EmailOwnershipBackendTests(PostgresTestCase):
    def setUp(self):
        store.init()
        registration.reset_ready()
        registration.init()

    def pool(self, email, *, source=store.OUTLOOK_POOL, status="used", **fields):
        row_id = store.insert_row(source, {
            "email": email,
            "status": status,
            "used_at": None if status == "available" else "2026-11-01T00:00:00",
            **fields,
        })
        return store.get_row(source, row_id)

    def attempt(self, *, email, snapshot, account_id=None, checkpoint="failed"):
        with store.transaction() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                INSERT INTO {registration._table('registration_attempts')}
                    (attempt_uuid,email,email_snapshot,account_id,checkpoint,
                     remote_account_state,local_account_state)
                VALUES (%s,%s,%s,%s,%s,'confirmed','none')
                RETURNING id
                """,
                (uuid.uuid4().hex, email, snapshot, account_id, checkpoint),
            )
            return int(cur.fetchone()["id"])

    def test_stale_pool_account_id_does_not_bind_another_email(self):
        account_id = store.insert_row(store.ACCOUNTS, {"email": "other@example.test"})
        row = self.pool("owned@example.test", registered_account_id=account_id)

        result = admin_repository.list_email_pool(
            admin_repository.PageRequest(page=1, page_size=20, filters={"source": "outlook"})
        )
        item = next(item for item in result["items"] if item["email"] == row["email"])

        self.assertIsNone(item["registered_account_id"])
        self.assertEqual("used_unbound", item["usage_state"])

    def test_attempt_retry_success_belongs_only_to_current_attempt_email(self):
        old = self.pool("old@example.test")
        new = self.pool("new@example.test")
        account_id = store.insert_row(store.ACCOUNTS, {
            "email": new["email"],
            "access_token": "fixture-token",
            "extra_json": json.dumps({"registration_checkpoint": "registered"}),
        })
        self.attempt(email=new["email"], snapshot=old["email"], account_id=account_id, checkpoint="completed")

        result = admin_repository.list_email_pool(
            admin_repository.PageRequest(page=1, page_size=20, filters={"source": "outlook"})
        )
        items = {item["email"]: item for item in result["items"]}

        self.assertEqual("used_unbound", items[old["email"]]["usage_state"])
        self.assertEqual("bound", items[new["email"]]["usage_state"])
        self.assertEqual(account_id, items[new["email"]]["registered_account_id"])

    def test_existing_candidate_account_protects_delete_but_deleted_account_does_not(self):
        candidate = self.pool("candidate@example.test", status="available")
        candidate_account = store.insert_row(store.ACCOUNTS, {"email": candidate["email"]})
        store.patch_row(store.OUTLOOK_POOL, candidate["id"], {"registered_account_id": candidate_account})

        self.assertFalse(local_imports.delete_butler_email(candidate["email"]))
        self.assertFalse(db.delete_pool_emails("outlook", [candidate["email"]])["deleted"])
        skipped = db.delete_pool_emails("outlook", [candidate["email"]])["skipped"]
        self.assertEqual("email_account_linked", skipped[0]["reason_code"])
        bulk = bulk_mutations.delete_many([f"outlook:{candidate['email']}"])
        self.assertEqual("email_account_linked", bulk[0].reason_code)

        completed = self.pool(
            "deleted-account@example.test", source=store.EMAIL_BUTLER_POOL, status="used"
        )
        completed_account = store.insert_row(store.ACCOUNTS, {
            "email": completed["email"],
            "access_token": "fixture-token",
        })
        self.attempt(email=completed["email"], snapshot=completed["email"],
                     account_id=completed_account, checkpoint="completed")
        self.assertTrue(db.delete_account(acc_id=completed_account))
        self.assertTrue(local_imports.delete_butler_email(completed["email"]))
        self.assertEqual("tombstone", store.get_row(
            store.EMAIL_BUTLER_POOL, completed["id"]
        )["status"])
        status = store.get_row_by(
            store.EMAIL_SERVICE_SYNC, "event_key", f"return:email_butler:{completed['id']}"
        )
        self.assertEqual("local_only", status["state"])
        self.assertEqual("registration_confirmed", status["error_code"])
