"""邮箱 Migration 用例；由原测试类组合以保持公开节点身份。"""
from unittest.mock import patch
from config import email as cfg
from core.email import derivation as service
from core.storage import records as record_store
from core.storage.email import address_allocations as store
from tests.storage_support.legacy_email_derivation import seed_legacy_generation_receipt, seed_legacy_inventory
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_collection_transactions as transactions, email_import_fixtures


class EmailDerivationInventoryMigrationCases:
    def test_legacy_not_null_columns_are_migrated_without_touching_bound_rows(self):
        legacy = store.allocate_address(source="outlook", acquisition_id="legacy", owner_kind="registration_root",
            owner_id="legacy", profile_factory=service._outlook_profile)
        transactions.make_old_allocation_columns_not_null()
        record_store.reset_ready()
        record_store.init()
        self.assertEqual(len(self.seed_stock(1)), 1)
        self.assertEqual(store.find_allocation(acquisition_id="legacy")["id"], legacy["id"])
        self.assertEqual(store.find_allocation(acquisition_id="legacy")["state"], "reserved")


    def test_hme_old_request_and_acquisition_restore_without_sync_or_current_profile(self):
        other_records.create_icloud_mailbox( {
            "email": "mother@icloud.test", "status": "used", "account_id": "apple-test"})
        profile = store.create_inbox_profile(inbox_key="old-inbox", connector="forward_imap",
            credential_ref="TEST_OLD_INBOX", inbox_locator={"server": "imap.example.test", "email": "old@example.test", "port": 993})
        seed_legacy_inventory("icloud_hide", 2, "hme-request", inbox_profile_id=profile["id"])
        seed_legacy_generation_receipt("icloud_hide", 2, "hme-request",
            {"requested": 2, "created": 2, "reused": 0, "shortfall": 0, "reason_code": "", "reason": ""})
        original = store.claim_address(source="icloud_hide", owner_kind="registration_root", owner_id="hme-root", acquisition_id="hme-root")
        with patch.multiple(cfg, ICLOUD_HME_INBOX_MODE="forward_butler", ICLOUD_HME_BUTLER_BRIDGE_ENABLED=True), patch.object(
            service, "_forward_profile", side_effect=AssertionError("不能重建")
        ), patch("core.email.icloud_hide.client.sync_aliases", side_effect=AssertionError("不能同步")):
            again = service.generate_inventory("icloud_hide", 2, "hme-request")
            address = service.acquire_address("icloud_hide", owner_kind="registration_root", owner_id="hme-root", acquisition_id="hme-root")
        self.assertEqual(again["reused"], 2)
        self.assertEqual(address, original["address"])
        saved = email_queries.all_email_address_generation_requests()
        email_import_fixtures.delete_generation_requests([row["id"] for row in saved])
        with patch.object(store, "allocate_address", side_effect=AssertionError("历史库存不能补发")):
            legacy = service.generate_inventory("icloud_hide", 2, "hme-request")
        self.assertEqual((legacy["created"], legacy["reused"]), (0, 2))


    def test_new_inventory_for_every_source_is_rejected_before_profile_or_upstream_calls(self):
        for source in ("icloud_hide", "outlook"):
            for mode, bridge in (("forward_butler", False), ("forward_imap", True), ("forward_imap", False)):
                with self.subTest(source=source, mode=mode, bridge=bridge), patch.multiple(cfg,
                    ICLOUD_HME_INBOX_MODE=mode, ICLOUD_HME_BUTLER_BRIDGE_ENABLED=bridge
                ), patch.object(service, "_forward_profile", side_effect=AssertionError("不能创建本机收件配置")), patch.object(
                    service, "_outlook_profile", side_effect=AssertionError("不能创建Outlook路由")
                ), patch("core.email.icloud_hide.client.sync_aliases", side_effect=AssertionError("不能同步 Apple")):
                    with self.assertRaises(service.EmailDerivationError) as caught:
                        service.generate_inventory(source, 1, f"blocked-{source}-{mode}-{bridge}")
                    self.assertEqual(caught.exception.code, "email_derivation_source_disabled")
                    self.assertIn("Butler", str(caught.exception))
        self.assertEqual(store.list_allocations(), [])
        self.assertEqual(store.list_inbox_profiles(), [])
        self.assertEqual(email_queries.count_email_address_generation_requests(), 0)
