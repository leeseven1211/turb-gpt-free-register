"""邮箱换绑中的设备、会话与账号业务行应在同一事务内完成。"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage import accounts
from core.storage.accounts import credentials, device_profiles, protocol_sessions
from tests.storage_support import account_record_hooks
from tests.storage_support import email_change_device as facts
from tests.storage_support import record_fixtures as records
from tests.storage_support.device_profiles import encrypted_device_payload
from tests.support_pg import PostgresTestCase


class EmailChangeDeviceStorageTests(PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        self.old, self.new = "old@example.test", "parent+child@example.test"
        self.account_id = records.create_account({
            "email": self.old, "email_source": "outlook", "access_token": "synthetic-old",
            "extra_json": {"account_password": "synthetic-existing"},
        })
        self.old_pool = records.create_outlook_mailbox({
            "email": self.old, "status": "used", "registered_account_id": self.account_id,
        })
        self.assertTrue(device_profiles.save_profile(self.account_id, self.old, {"device_id": "initial"}))
        self.assertTrue(protocol_sessions.save_session(self.account_id, self.old, {"sample": "A"}))

    def snapshot(self):
        return (
            records.snapshot_account(self.account_id), records.snapshot_outlook_mailbox(self.old_pool),
            encrypted_device_payload(self.account_id), facts.cache_snapshot(self.account_id),
        )

    def change(self, target=None):
        return accounts.finish_account_email_change(
            self.account_id, ok=True, new_email=target or self.new, source="outlook",
        )

    def test_two_changes_preserve_profile_without_reactivating_an_old_cache(self):
        self.assertTrue(self.change())
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.old))
        self.assertEqual(device_profiles.load_profile(self.account_id, self.new)["device_id"], "initial")
        self.assertIsNone(facts.cache_snapshot(self.account_id))
        protocol_sessions.save_session(self.account_id, self.new, {"sample": "B"})
        self.assertTrue(self.change(self.old))
        self.assertEqual(device_profiles.load_profile(self.account_id, self.old)["device_id"], "initial")
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.new))
        self.assertIsNone(facts.cache_snapshot(self.account_id))

    def test_real_change_removes_even_a_cache_with_historical_email(self):
        facts.orphan_cache(self.account_id)
        self.assertTrue(self.change())
        self.assertIsNone(facts.cache_snapshot(self.account_id))

    def test_unproven_same_target_never_rewrites_new_account_or_current_mailbox(self):
        self.assertTrue(self.change())
        current = records.create_outlook_mailbox({
            "email": self.new, "status": "used", "registered_account_id": self.account_id,
        })
        credentials.save_session(self.account_id, "synthetic-new")
        records.update_account(self.account_id, {"live_check_ok": True, "live_check_status": "success"})
        protocol_sessions.save_session(self.account_id, self.new, {"sample": "B"})
        before = self.snapshot(), records.snapshot_outlook_mailbox(current)
        self.assertFalse(self.change("  " + self.new.upper() + "  "))
        self.assertFalse(accounts.finish_account_email_change(
            self.account_id, ok=False, new_email=self.new, source="outlook", outcome="request_unknown",
        ))
        self.assertEqual(before, (self.snapshot(), records.snapshot_outlook_mailbox(current)))

    def test_concurrent_same_target_has_one_real_commit(self):
        ready = Barrier(2)

        def contender():
            ready.wait(timeout=10)
            return self.change()

        with ThreadPoolExecutor(max_workers=2) as workers:
            results = [workers.submit(contender) for _ in range(2)]
            self.assertEqual(sorted(result.result(timeout=15) for result in results), [False, True])
        self.assertEqual(device_profiles.load_profile(self.account_id, self.new)["device_id"], "initial")
        self.assertIsNone(facts.cache_snapshot(self.account_id))

    def test_wrong_key_blocks_commit_without_altering_any_business_row(self):
        before = self.snapshot()
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            with self.assertRaises(RuntimeError):
                self.change()
        self.assertEqual(self.snapshot(), before)

    def allocation(self, address, *, owner=None):
        parent = "parent@example.test"
        return records.create_email_address_allocation({
            "address": address, "address_norm": address, "source": "icloud_hide",
            "parent_kind": account_record_hooks.icloud_parent_kind(),
            "parent_id": records.create_icloud_mailbox({"email": parent, "status": "used"}),
            "parent_address": parent, "inbox_profile_id": 1, "strategy": "plus_tag", "tag": "child",
            "acquisition_id": "test:rollback", "owner_kind": "registration_root", "owner_id": address,
            "state": "reserved" if owner is None else "used", "account_id": owner,
        })

    def test_credential_failure_rolls_back_allocation_profile_and_cache(self):
        allocation = self.allocation(self.new)
        before = self.snapshot(), records.snapshot_email_address_allocation(allocation)
        with patch.object(credentials, "save_session", return_value={}):
            with self.assertRaisesRegex(RuntimeError, "凭据写回失败"):
                accounts.finish_account_email_change(
                    self.account_id, ok=True, new_email=self.new, source="icloud_hide",
                )
        self.assertEqual(before, (self.snapshot(), records.snapshot_email_address_allocation(allocation)))

    def test_unconfirmed_recovery_blocks_claim_and_writeback(self):
        facts.recovery_checkpoint(self.account_id, self.old, pending=None)
        before = self.snapshot()
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook"))
        self.assertFalse(self.change())
        self.assertEqual(before, self.snapshot())

    def test_pending_recovery_is_checked_again_after_claim(self):
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook"))
        facts.recovery_checkpoint(self.account_id, self.old, pending=True)
        before = self.snapshot()
        self.assertFalse(self.change())
        self.assertEqual(before, self.snapshot())

    def test_completed_recovery_allows_change(self):
        facts.recovery_checkpoint(self.account_id, self.old, pending=False)
        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook"))
        self.assertTrue(self.change())

    def test_recovery_cannot_be_ignored_when_the_key_is_wrong(self):
        from core.storage.accounts import password_recovery

        facts.recovery_checkpoint(self.account_id, self.old, pending=True)
        before = self.snapshot()
        with patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()}):
            with self.assertRaisesRegex(password_recovery.PasswordRecoveryError, "credential_decryption_failed"):
                accounts.claim_account_email_change(self.account_id, "outlook")
        self.assertEqual(before, self.snapshot())

    def test_occupied_target_preserves_every_business_row(self):
        records.create_account({"email": self.new.upper()})
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "新邮箱已被其它账号占用"):
            self.change()
        self.assertEqual(before, self.snapshot())

    def test_mismatched_original_email_cannot_claim_a_historical_profile(self):
        records.update_account(self.account_id, {"email": "renamed@example.test"})
        before = self.snapshot()
        with self.assertRaisesRegex(RuntimeError, "binding_conflict"):
            self.change()
        self.assertEqual(before, self.snapshot())

    def test_last_pool_update_failure_rolls_back_account_credentials_and_device(self):
        def fail_pool(entity, changes):
            if entity == "outlook" and changes.get("status") == "replaced":
                raise RuntimeError("synthetic_pool_failure")

        before = self.snapshot()
        with patch("core.storage.records.patch_row", side_effect=account_record_hooks.intercept_writes(fail_pool)):
            with self.assertRaisesRegex(RuntimeError, "synthetic_pool_failure"):
                self.change()
        self.assertEqual(self.snapshot(), before)

    def test_warm_change_uses_one_connection_and_fixed_query_count(self):
        from tests.storage_support.account_statement_capture import count_connections, observe_statements

        self.assertTrue(accounts.claim_account_email_change(self.account_id, "outlook"))
        with count_connections() as connections, observe_statements() as statements:
            self.assertTrue(self.change())
        self.assertEqual(connections.call_count, 1)
        self.assertEqual(statements.call_count, 25)
        with count_connections() as connections, observe_statements() as statements:
            self.assertFalse(self.change())
        self.assertEqual(connections.call_count, 1)
        self.assertEqual(statements.call_count, 2)

    def test_legacy_claim_and_running_updates_cannot_take_over_a_pending_operation(self):
        records.update_account(self.account_id, {
            "email_change_status": "running", "email_change_started_at": "2000-01-01T00:00:00",
            "email_change_pending_op": {"run_id": 11},
        })
        before = self.snapshot()
        self.assertFalse(accounts.claim_account_email_change(self.account_id, "outlook"))
        self.assertFalse(accounts.mark_account_email_change_running(self.account_id, self.new, source="outlook"))
        self.assertEqual(before, self.snapshot())

    def test_running_cannot_start_without_prior_claim(self):
        before = self.snapshot()
        self.assertFalse(accounts.mark_account_email_change_running(self.account_id, self.new))
        self.assertEqual(before, self.snapshot())

    def assert_foreign_allocation_preserved(self, address):
        allocation = self.allocation(address, owner=self.account_id + 1)
        before = self.snapshot(), records.snapshot_email_address_allocation(allocation)
        with self.assertRaisesRegex(ValueError, "分配已绑定其它账号"):
            self.change()
        self.assertEqual(before, (self.snapshot(), records.snapshot_email_address_allocation(allocation)))

    def test_target_allocation_cannot_be_taken_from_another_owner(self):
        self.assert_foreign_allocation_preserved(self.new)

    def test_old_allocation_cannot_be_marked_replaced_for_another_owner(self):
        self.assert_foreign_allocation_preserved(self.old)

    def test_unconfirmed_allocation_write_must_abort_the_transaction(self):
        allocation = self.allocation(self.new)
        before = self.snapshot(), records.snapshot_email_address_allocation(allocation)
        with patch("core.storage.email.address_allocations.mark_allocation_state", return_value=None):
            with self.assertRaisesRegex(RuntimeError, "分配写回失败"):
                self.change()
        self.assertEqual(before, (self.snapshot(), records.snapshot_email_address_allocation(allocation)))

    def test_old_pool_entry_of_another_account_is_not_marked_replaced(self):
        from tests.storage_support.other_records import update_outlook_mailbox

        update_outlook_mailbox(self.old_pool, {"registered_account_id": self.account_id + 1})
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "原邮箱池记录已绑定其它账号"):
            self.change()
        self.assertEqual(before, self.snapshot())
