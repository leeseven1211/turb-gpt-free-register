"""SalesStoreTests：shops 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from tests.storage_support import sales_transaction_scenarios
from tests.sales.test_sales_service import FakeSource
from core.sales import service, store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    from core.sales.store import SalesError


class SalesStoreShopsCases:
    def test_legacy_archive_recovery_is_cancelled_after_shop_archived(self):
        shop = store.save_shop({"name": "归档恢复店铺", "owner_id": "local"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "archive-recovery-goods", "name": "归档恢复商品"}],
        )[0]
        item = store.add_item(source_id="oracle", account_id=502, email="archive-recovery@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="archive-recovery-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="archive-recovery-inventory",
        )

        store.patch_item(item["id"], {"archive_pending": True}, event="legacy_pending")
        source = FakeSource({
            "id": 502, "email": "archive-recovery@example.test", "archived": False,
            "delivery_line": "archive-recovery@example.test----password----2FA",
        })
        with patch.object(service, "executor_id", return_value="local"), \
                patch.object(service, "account_source", return_value=source):
            service.delete_shop(shop["id"])
            result = service.process_archives()

        self.assertEqual(0, result["archived_count"])
        self.assertEqual(1, result["cancelled_count"])
        self.assertEqual([], source.archive_calls)
        self.assertFalse(store.get_item(item["id"])["archived"])
        self.assertFalse(store.get_item(item["id"])["archive_pending"])
        self.assertEqual("archive_cancelled", store.list_events(item["id"])[-1]["event"])


    def test_delete_shop_rejects_active_task_under_shop_lock(self):
        shop = store.save_shop({"name": "任务中的店铺", "owner_id": "local"})
        with patch.object(service, "executor_id", return_value="local"), \
                patch.object(service.task_gateway, "notify_dispatch"):
            service.submit_sync(shop["id"], request_key="delete-busy")
            sales_transaction_scenarios.mark_latest_sync_stopping()
            with self.assertRaises(SalesError) as raised:
                service.delete_shop(shop["id"])

        self.assertEqual("shop_delete_busy", raised.exception.code)
        self.assertEqual(409, raised.exception.status)
        self.assertIsNotNone(store.get_shop(shop["id"]))


    def test_freeze_sets_pending_and_confirmation_does_not_create_archive_intent(self):
        shop = store.save_shop({"name": "小铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一"}],
        )[0]
        item = store.add_item(source_id="local", account_id=11, email="pending@example.test")
        frozen = store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="pending-material",
            delivery_ciphertext="ciphertext",
        )
        self.assertEqual("pending", frozen["sync_status"])
        self.assertEqual([], store.list_archive_pending())
        listed = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-pending",
        )
        self.assertFalse(listed["archive_pending"])
        self.assertEqual([], store.list_archive_pending())


    def test_confirm_sold_cannot_be_downgraded_by_old_snapshot(self):
        shop = store.save_shop({"name": "小铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一"}],
        )[0]
        item = store.add_item(source_id="local", account_id=12, email="sold@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="sold-material",
            delivery_ciphertext="ciphertext",
        )
        sold = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-sold",
            sold=True,
            order_ref="order-1",
            order_amount=20,
            paid_at="2026-11-27T10:00:00+00:00",
        )
        self.assertEqual("sold", sold["status"])
        old_snapshot = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            external_inventory_id="inventory-sold",
            sold=False,
        )
        self.assertEqual("sold", old_snapshot["status"])


    def test_two_sources_with_same_account_id_can_be_created_concurrently(self):
        def add(source_id: str):
            return store.add_item(
                source_id=source_id,
                account_id=99,
                email=f"{source_id}@example.test",
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(add, ("local", "oracle")))
        self.assertEqual(2, len({row["id"] for row in results}))
        self.assertEqual(
            {"local", "oracle"},
            {row["source_id"] for row in store.get_items([row["id"] for row in results])},
        )


    def test_pending_queries_are_owner_scoped_and_inventory_lookup_is_private(self):
        shop = store.save_shop({"name": "恢复店铺", "owner_id": "oracle"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "recover-goods", "name": "恢复商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=100, email="recover@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="recover-material",
            delivery_ciphertext="recover-ciphertext",
        )
        self.assertEqual([], store.list_listing_pending(owner_id="local"))
        pending = store.list_listing_pending(owner_id="oracle")
        self.assertEqual([item["id"]], [row["id"] for row in pending])
        found = store.find_inventory_items(
            shop["id"],
            fingerprints=["recover-material"],
        )
        self.assertEqual("recover-ciphertext", found[0]["delivery_ciphertext"])
        self.assertEqual("recover-material", found[0]["fingerprint"])


    def test_status_counts_follow_non_status_filters(self):
        first = store.add_item(source_id="local", account_id=101, email="one@example.test")
        second = store.add_item(source_id="local", account_id=102, email="two@example.test")
        store.patch_item(first["id"], {"status": "listed"})
        result = store.list_items(source_id="local", status="listed")
        self.assertEqual(1, result["total"])
        self.assertEqual({"all": 2, "for_sale": 1, "listed": 1, "sold": 0}, result["counts"])


    def test_freeze_retry_preserves_original_target_and_delivery_material(self):
        shop = store.save_shop({"name": "重试店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "retry-goods", "name": "重试商品"}],
        )[0]
        other_shop = store.save_shop({"name": "另一店铺"})
        other_product = store.replace_products(
            other_shop["id"],
            [{"external_product_id": "other-goods", "name": "另一商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=103, email="retry@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="retry-original", delivery_ciphertext="cipher-original",
        )
        retried = store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="retry-original", delivery_ciphertext="cipher-new",
        )
        private = store.get_item(item["id"], private=True)
        self.assertEqual("retry-original", private["fingerprint"])
        self.assertEqual("cipher-original", private["delivery_ciphertext"])
        self.assertEqual("pending", retried["sync_status"])
        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                item["id"], shop_id=other_shop["id"], product_id=other_product["id"],
                fingerprint="retry-original", delivery_ciphertext="cipher-original",
            )
        self.assertEqual("listing_target_immutable", raised.exception.code)
