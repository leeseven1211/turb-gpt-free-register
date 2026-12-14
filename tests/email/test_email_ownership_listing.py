"""完整地址的列表分类、筛选与旧任务链不能互相污染。"""
import uuid
from unittest.mock import patch

from core.storage import admin_repository as repo, postgres as pg, records as store, registration
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import email_ownership_listing_facts as db_facts


class EmailOwnershipListingTests(PostgresTestCase):
    def setUp(self):
        store.init()

    def pool(self, address, **fields):
        return other_records.create_outlook_mailbox( {
            "email": address, "status": "used", "used_at": "2026-11-01T00:00:00", **fields,
        })

    def listing(self, **filters):
        return repo.list_email_pool(repo.PageRequest(page=1, page_size=50, filters=filters))

    def facts(self):
        registration.reset_ready()
        registration.init()

    def attempt(self, email, snapshot, account_id=None, checkpoint="completed"):
        return db_facts.attempt_facts(account_id, checkpoint, email, snapshot)

    def test_listing_works_before_optional_registration_tables_exist(self):
        self.pool("only@example.test")
        db_facts.listing_works_before_optional_registration_tables_exist_fixture()
        result = self.listing(usage="used_unbound")
        self.assertEqual(1, result["total"])
        self.assertEqual("used_unbound", result["items"][0]["usage_state"])

    def test_retry_success_never_becomes_success_of_earlier_failed_address(self):
        self.facts()
        for number, variant in enumerate(("old_old", "old_new", "new_old")):
            old, new = f"old{number}@example.test", f"new{number}@example.test"
            self.pool(old)
            self.pool(new)
            account_id = other_records.create_account( {"email": new, "access_token": "fixture"})
            email, snapshot = {
                "old_old": (old, old), "old_new": (old, new), "new_old": (new, old),
            }[variant]
            attempt_id = self.attempt(email, snapshot, account_id)
            root = other_records.create_registration_job( {"email": old, "status": "failed", "attempt_id": attempt_id})
            other_records.create_registration_job( {
                "email": new, "status": "success", "attempt_id": attempt_id,
                "root_job_id": root, "account_id": account_id,
            })
        result = self.listing(usage="used_unbound")
        self.assertEqual(3, result["total"])
        self.assertEqual({f"old{n}@example.test" for n in range(3)}, {r["email"] for r in result["items"]})
        self.assertTrue(all(r["registered_account_id"] is None for r in result["items"]))
        self.assertTrue(all(r["usage_state"] == "used_unbound" for r in result["items"]))

    def test_usage_filter_matches_display_for_available_bound_and_original_addresses(self):
        self.pool(" Current@Example.Test ", status="available", used_at=None)
        self.pool("Original@example.test")
        account_id = other_records.create_account( {
            "email": "current@example.test", "archived": True,
            "original_email_line": " original@example.test ====fixture",
        })
        bound = self.listing(usage="bound")
        replaced = self.listing(usage="replaced")
        self.assertEqual(1, bound["total"])
        self.assertEqual("bound", bound["items"][0]["usage_state"])
        self.assertEqual(account_id, bound["items"][0]["registered_account_id"])
        self.assertEqual(1, replaced["total"])
        self.assertEqual("replaced", replaced["items"][0]["usage_state"])
        self.assertEqual(account_id, replaced["items"][0]["registered_account_id"])

    def test_deleted_account_and_unbound_registration_filters_do_not_overlap(self):
        self.facts()
        deleted, historical = "deleted@example.test", "history@example.test"
        self.pool(deleted)
        self.pool(historical, access_token="fixture")
        self.attempt(deleted, deleted, 99999)
        deleted_result = self.listing(usage="account_deleted")
        history_result = self.listing(usage="registered_unbound")
        self.assertEqual([deleted], [r["email"] for r in deleted_result["items"]])
        self.assertEqual([historical], [r["email"] for r in history_result["items"]])
        for state, result in (("account_deleted", deleted_result), ("registered_unbound", history_result)):
            self.assertEqual(1, result["total"])
            self.assertTrue(all(r["usage_state"] == state for r in result["items"]))

    def test_exact_persisted_event_survives_attempt_address_changes(self):
        self.facts()
        old, new = "event-old@example.test", "event-new@example.test"
        self.pool(old)
        self.pool(new)
        attempt_id = self.attempt(new, old, 99999)
        db_facts.exact_persisted_event_survives_attempt_address_changes_fixture(attempt_id)
        result = self.listing()
        rows = {r["email"]: r for r in result["items"]}
        self.assertEqual("used_unbound", rows[old]["usage_state"])
        self.assertEqual("account_deleted", rows[new]["usage_state"])

    def test_legacy_persisted_event_without_detail_still_records_unambiguous_address(self):
        self.facts()
        address = "legacy-event@example.test"
        self.pool(address)
        attempt_id = self.attempt(address, address, checkpoint="failed")
        db_facts.legacy_persisted_event_without_detail_still_records_unambiguous_address_fixture(attempt_id)
        result = self.listing(usage="registered_unbound")
        self.assertEqual([address], [r["email"] for r in result["items"]])

    def test_current_address_takes_precedence_over_another_accounts_original_address(self):
        address = "shared@example.test"
        self.pool(address)
        other_records.create_account( {
            "email": "after-change@example.test", "original_email_line": address, "email_change_status": "success",
        })
        current = other_records.create_account( {"email": address})
        result = self.listing(usage="bound")
        self.assertEqual(1, result["total"])
        self.assertEqual(current, result["items"][0]["registered_account_id"])
        self.assertEqual(0, self.listing(usage="replaced")["total"])

    def test_deleted_retry_account_belongs_to_the_successful_job_address(self):
        self.facts()
        old, new = "failed-old@example.test", "success-deleted@example.test"
        self.pool(old)
        self.pool(new)
        attempt_id = self.attempt(old, old, 99999)
        root = other_records.create_registration_job( {"email": old, "status": "failed", "attempt_id": attempt_id})
        other_records.create_registration_job( {
            "email": new, "status": "success", "attempt_id": attempt_id,
            "root_job_id": root, "account_id": 99999,
        })
        self.assertEqual([old], [r["email"] for r in self.listing(usage="used_unbound")["items"]])
        self.assertEqual([new], [r["email"] for r in self.listing(usage="account_deleted")["items"]])

    def test_page_size_does_not_add_per_address_queries(self):
        from psycopg import Cursor

        self.facts()
        for number in range(20):
            self.pool(f"query-budget-{number}@example.test")
        counts = []
        execute = Cursor.execute
        for page_size in (1, 20):
            queries = []

            def measured(cursor, query, params=None, **kwargs):
                queries.append(str(query))
                return execute(cursor, query, params, **kwargs)

            with patch.object(Cursor, "execute", measured):
                result = repo.list_email_pool(repo.PageRequest(page=1, page_size=page_size))
            self.assertEqual(page_size, len(result["items"]))
            self.assertLessEqual(len(queries), 5)
            counts.append(len(queries))
        self.assertEqual(counts[0], counts[1])

    def test_fast_path_matches_usage_filtered_slow_path_across_all_states(self):
        self.facts()
        self.pool("fast-bound@example.test", status="available", used_at=None)
        bound_account = other_records.create_account( {"email": "fast-bound@example.test", "archived": True})
        self.pool("fast-replaced@example.test")
        replaced_account = other_records.create_account( {
            "email": "fast-new@example.test",
            "original_email_line": "fast-replaced@example.test====fixture",
        })
        self.pool("fast-deleted@example.test")
        self.attempt("fast-deleted@example.test", "fast-deleted@example.test", 99999)
        self.pool("fast-reg-unbound@example.test", access_token="tok")
        self.pool("fast-used-unbound@example.test", status="used")

        fast_rows = {
            row["email"]: row
            for row in self.listing(source="outlook")["items"]
        }
        expected_ids = {
            "fast-bound@example.test": bound_account,
            "fast-replaced@example.test": replaced_account,
            "fast-deleted@example.test": None,
            "fast-reg-unbound@example.test": None,
            "fast-used-unbound@example.test": None,
        }
        for state, address in (
            ("bound", "fast-bound@example.test"),
            ("replaced", "fast-replaced@example.test"),
            ("account_deleted", "fast-deleted@example.test"),
            ("registered_unbound", "fast-reg-unbound@example.test"),
            ("used_unbound", "fast-used-unbound@example.test"),
        ):
            slow_items = self.listing(source="outlook", usage=state)["items"]
            self.assertEqual([address], [row["email"] for row in slow_items])
            self.assertEqual(state, fast_rows[address]["usage_state"])
            self.assertEqual(expected_ids[address], fast_rows[address]["registered_account_id"])
            self.assertEqual(slow_items[0]["linked_account_status"], fast_rows[address]["linked_account_status"])
