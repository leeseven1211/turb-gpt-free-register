# -*- coding: utf-8 -*-
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core import db
from core.storage import records as rs
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records


class ICloudHidePoolTests(PostgresTestCase):
    def setUp(self):
        from tests.support_email_service_facts import confirmed_service_facts
        self.facts = confirmed_service_facts()
        self.acknowledge = self.facts.__enter__()
        self.addCleanup(self.facts.__exit__, None, None, None)

    def sync_aliases(self, *args, **kwargs):
        result = db.sync_icloud_hide_aliases(*args, **kwargs)
        self.acknowledge()
        return result

    def tearDown(self):
        pass

    def test_sync_claim_and_release_unconsumed(self):
        result = self.sync_aliases([
            {
                "email": "one@example.com",
                "anonymousId": "anon-1",
                "label": "One",
                "forwardToEmail": "owner@gmail.com",
                "active": True,
            },
            {"email": "off@example.com", "anonymousId": "anon-2", "label": "Off", "active": False},
        ], "acc-1")
        self.assertEqual(result["inserted"], 2)
        self.assertEqual(db.icloud_hide_email_pool_summary()["available"], 1)
        self.assertEqual(db.icloud_hide_email_pool_summary()["disabled"], 1)

        claimed = db.claim_next_icloud_hide_email("acc-1")
        self.assertEqual(claimed["email"], "one@example.com")
        self.assertEqual(claimed["status"], "used")
        self.assertEqual(claimed["forward_to_email"], "owner@gmail.com")
        self.assertTrue(db.release_unconsumed_icloud_hide_email("one@example.com", note="task stopped"))
        self.assertEqual(db.get_icloud_hide_email_by_email("one@example.com")["status"], "available")

    def test_claim_can_restrict_to_multiple_accounts(self):
        self.sync_aliases([{"email": "a@example.com", "active": True}], "acc-a")
        self.sync_aliases([{"email": "b@example.com", "active": True}], "acc-b")

        claimed = db.claim_next_icloud_hide_email(account_ids=["acc-b"])

        self.assertEqual(claimed["email"], "b@example.com")
        self.assertEqual(db.get_icloud_hide_email_by_email("a@example.com")["status"], "available")

    def test_claim_excludes_alias_already_seen_in_same_registration_batch(self):
        self.sync_aliases([
            {"email": "old@example.com", "active": True},
            {"email": "fresh@example.com", "active": True},
        ], "acc-a")
        self.assertTrue(db.claim_registration_batch_email(
            "batch-a", "old@example.com", job_id=1, email_source="icloud_hide"
        ))

        claimed = db.claim_next_icloud_hide_email(
            account_ids=["acc-a"],
            batch_id="batch-a",
        )

        self.assertEqual(claimed["email"], "fresh@example.com")
        self.assertEqual(db.get_icloud_hide_email_by_email("old@example.com")["status"], "available")

    def test_atomic_claim_excludes_pre_claim_table_registration_job(self):
        self.sync_aliases([
            {"email": "old@example.com", "active": True},
            {"email": "fresh@example.com", "active": True},
        ], "acc-a")
        old_job = db.create_job("icloud_hide", batch_id="batch-a")
        db.update_job(old_job["id"], email="old@example.com")

        claimed = db.claim_next_icloud_hide_email(
            account_ids=["acc-a"],
            batch_id="batch-a",
            job_id=old_job["id"] + 1,
            email_source="icloud_hide",
        )

        self.assertEqual(claimed["email"], "fresh@example.com")
        self.assertEqual(
            db.get_icloud_hide_email_by_email("old@example.com")["status"],
            "available",
        )

    def test_batch_claim_is_durable_in_same_transaction_as_pool_claim(self):
        self.sync_aliases([
            {"email": "one@example.com", "active": True},
        ], "acc-a")

        claimed = db.claim_next_icloud_hide_email(
            account_ids=["acc-a"],
            batch_id="batch-a",
            job_id=17,
            email_source="icloud_hide",
        )

        self.assertEqual(claimed["email"], "one@example.com")
        row = rs.get_row_by(
            rs.REGISTRATION_BATCH_EMAIL_CLAIMS,
            "claim_key",
            "batch-a\x1fone@example.com",
        )
        self.assertIsNotNone(row)
        self.assertEqual(row["job_id"], 17)
        self.assertTrue(db.claim_registration_batch_email(
            "batch-a", "one@example.com", job_id=17, email_source="icloud_hide"
        ))

    def test_batch_claim_failure_rolls_back_pool_claim(self):
        self.sync_aliases([
            {"email": "one@example.com", "active": True},
        ], "acc-a")

        with patch.object(rs, "insert_row_if_absent", side_effect=RuntimeError("claim write failed")):
            with self.assertRaisesRegex(RuntimeError, "claim write failed"):
                db.claim_next_icloud_hide_email(
                    account_ids=["acc-a"],
                    batch_id="batch-a",
                    job_id=17,
                    email_source="icloud_hide",
                )

        self.assertEqual(
            db.get_icloud_hide_email_by_email("one@example.com")["status"],
            "available",
        )

    def test_batch_claim_retries_postgres_deadlock(self):
        from psycopg.errors import DeadlockDetected

        self.sync_aliases([
            {"email": "one@example.com", "active": True},
        ], "acc-a")

        claim_next_row = rs.claim_next_row
        attempts = []

        def claim_with_deadlock(*args, **kwargs):
            row = claim_next_row(*args, **kwargs)
            attempts.append(row["email"] if row else None)
            if len(attempts) == 1:
                raise DeadlockDetected("模拟领取事务发生 deadlock")
            return row

        with patch.object(rs, "claim_next_row", side_effect=claim_with_deadlock), patch(
            "core.storage.email.pool_repository.time"
        ) as clock:
            claimed = db.claim_next_icloud_hide_email(
                account_ids=["acc-a"],
                batch_id="batch-a",
                job_id=17,
                email_source="icloud_hide",
            )

        self.assertEqual(attempts, ["one@example.com", "one@example.com"])
        self.assertEqual(claimed["status"], "used")
        row = rs.get_row_by(rs.REGISTRATION_BATCH_EMAIL_CLAIMS, "claim_key", "batch-a\x1fone@example.com")
        self.assertEqual(row["job_id"], 17)
        clock.sleep.assert_called_once_with(0.05)

    def test_concurrent_batch_claims_receive_distinct_aliases(self):
        self.sync_aliases([
            {"email": "one@example.com", "active": True},
            {"email": "two@example.com", "active": True},
        ], "acc-a")

        def claim(job_id):
            return db.claim_next_icloud_hide_email(
                account_ids=["acc-a"],
                batch_id="batch-a",
                job_id=job_id,
                email_source="icloud_hide",
            )

        with ThreadPoolExecutor(max_workers=2) as executor:
            rows = list(executor.map(claim, (17, 18)))

        self.assertEqual(
            {row["email"] for row in rows},
            {"one@example.com", "two@example.com"},
        )
        claims = rs.list_rows(
            rs.REGISTRATION_BATCH_EMAIL_CLAIMS,
            where='"batch_id" = %s',
            params=("batch-a",),
        )
        self.assertEqual({row["job_id"] for row in claims}, {17, 18})

    def test_summary_is_grouped_by_account(self):
        self.sync_aliases([
            {"email": "a1@example.com", "active": True},
            {"email": "a2@example.com", "active": True},
        ], "acc-a")
        self.sync_aliases([{"email": "b1@example.com", "active": False}], "acc-b")
        db.claim_next_icloud_hide_email("acc-a")

        grouped = {row["account_id"]: row for row in db.icloud_hide_email_pool_summary_by_account()}

        self.assertEqual(grouped["acc-a"]["available"], 1)
        self.assertEqual(grouped["acc-a"]["used"], 1)
        self.assertEqual(grouped["acc-b"]["disabled"], 1)

    def test_registered_alias_is_not_released(self):
        other_records.create_account( {"email": "bound@example.com"})
        self.sync_aliases([{"email": "bound@example.com", "active": True}], "acc-1")
        self.assertEqual(db.get_icloud_hide_email_by_email("bound@example.com")["status"], "used")
        self.assertFalse(db.release_unconsumed_icloud_hide_email("bound@example.com"))

    def test_full_sync_disables_missing_alias_but_partial_sync_does_not(self):
        self.sync_aliases([
            {"email": "keep@example.com", "active": True},
            {"email": "missing@example.com", "active": True},
        ], "acc-1")
        self.sync_aliases([{"email": "new@example.com", "active": True}], "acc-1", full_snapshot=False)
        self.assertEqual(db.get_icloud_hide_email_by_email("missing@example.com")["status"], "available")

        self.sync_aliases([
            {"email": "keep@example.com", "active": True},
            {"email": "new@example.com", "active": True},
        ], "acc-1")
        missing = db.get_icloud_hide_email_by_email("missing@example.com")
        self.assertEqual(missing["status"], "disabled")
        self.assertEqual(missing["disabled_reason"], "remote_missing")

    def test_active_sync_reactivates_legacy_route_disabled_alias(self):
        other_records.create_icloud_mailbox( {
            "email": "relay@example.com",
            "status": "disabled",
            "account_id": "acc-1",
            "remote_active": True,
        })
        self.sync_aliases([{"email": "relay@example.com", "active": True}], "acc-1")

        saved_row = db.get_icloud_hide_email_by_email("relay@example.com")
        self.assertEqual(saved_row["status"], "available")
        self.assertNotIn("disabled_reason", saved_row)
