"""SalesStoreTests：listing 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from core.sales import store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    from core.sales.store import SalesError


class SalesStoreListingCases:
    def test_confirm_retry_preserves_external_and_order_facts(self):
        shop = store.save_shop({"name": "回读店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "readback-goods", "name": "回读商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=104, email="readback@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="readback-material", delivery_ciphertext="ciphertext",
        )
        first = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="inventory-readback", sold=True,
            order_ref="order-readback", order_amount=25, paid_at="2026-11-27T10:00:00+00:00",
        )
        second = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=False,
        )
        self.assertEqual("sold", second["status"])
        self.assertEqual(first["external_inventory_id"], second["external_inventory_id"])
        self.assertEqual("order-readback", second["order_ref"])
        self.assertEqual(25.0, second["order_amount"])
        self.assertEqual(first["paid_at"], second["paid_at"])
        searched = store.list_items(q="order-readback", status="sold")
        self.assertEqual([item["id"]], [row["id"] for row in searched["items"]])
        self.assertEqual({"all": 1, "for_sale": 0, "listed": 0, "sold": 1}, searched["counts"])
        with self.assertRaises(SalesError) as raised:
            store.confirm_inventory(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                external_inventory_id="different-inventory", sold=False,
            )
        self.assertEqual("external_inventory_conflict", raised.exception.code)


    def test_duplicate_add_does_not_replace_frozen_account_snapshot(self):
        shop = store.save_shop({"name": "快照店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "snapshot-goods", "name": "快照商品"}],
        )[0]
        item = store.add_item(
            source_id="local", account_id=105, email="old@example.test",
            plan="old-plan", note="old-note",
        )
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="snapshot-material", delivery_ciphertext="ciphertext",
        )
        repeated = store.add_item(
            source_id="local", account_id=105, email="new@example.test",
            plan="new-plan", note="new-note",
        )
        self.assertEqual(item["id"], repeated["id"])
        self.assertEqual("old@example.test", repeated["email"])
        self.assertEqual("old-plan", repeated["plan"])
        self.assertEqual("old-note", repeated["note"])


    def test_patch_cannot_reassign_frozen_target_or_external_inventory(self):
        shop = store.save_shop({"name": "保护店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "protected-goods", "name": "保护商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=106, email="protected@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="protected-material", delivery_ciphertext="ciphertext",
        )
        with self.assertRaises(SalesError) as raised:
            store.patch_item(item["id"], {"shop_id": shop["id"] + 1})
        self.assertEqual("listing_target_immutable", raised.exception.code)
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="protected-inventory",
        )
        with self.assertRaises(SalesError) as raised:
            store.patch_item(item["id"], {"external_inventory_id": "other-inventory"})
        self.assertEqual("external_inventory_immutable", raised.exception.code)


    def test_archive_pending_owner_filter_uses_internal_owner_for_manual_items(self):
        item = store.add_item(source_id="local", account_id=107, email="manual-owner@example.test")
        store.patch_item(
            item["id"],
            {"status": "listed", "archive_pending": True, "archive_owner_id": "executor-a"},
            event="manual_status",
        )
        self.assertEqual([], store.list_archive_pending(owner_id="executor-b"))
        self.assertEqual([item["id"]], [row["id"] for row in store.list_archive_pending(owner_id="executor-a")])


    def test_freeze_persists_private_listing_binding_without_public_leak(self):
        shop = store.save_shop({"name": "绑定店铺", "external_shop_id": "external-shop"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "binding-goods", "goods_key": "binding-key", "name": "绑定商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=108, email="binding@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="binding-material", delivery_ciphertext="ciphertext",
            binding={
                "external_shop_id": "external-shop",
                "external_product_id": "binding-goods",
                "goods_key": "binding-key",
            },
        )
        public = store.get_item(item["id"])
        private = store.get_item(item["id"], private=True)
        self.assertNotIn("listing_binding", public)
        self.assertEqual(
            {
                "external_shop_id": "external-shop",
                "external_product_id": "binding-goods",
                "goods_key": "binding-key",
            },
            private["listing_binding"],
        )


    def test_historical_freeze_can_attach_manual_sold_without_changing_status_or_archive(self):
        shop = store.save_shop({"name": "历史店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "historical-goods", "name": "历史商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=109, email="historical@example.test")
        store.patch_item(item["id"], {"status": "sold", "archived": True}, event="manual_status")
        frozen = store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="historical-material", delivery_ciphertext="ciphertext",
            historical=True,
        )
        self.assertEqual("sold", frozen["status"])
        self.assertTrue(frozen["archived"])
        self.assertEqual("pending", frozen["sync_status"])


    def test_normal_freeze_rejects_manual_sold_without_historical_flag(self):
        shop = store.save_shop({"name": "普通店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "normal-goods", "name": "普通商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=110, email="normal@example.test")
        store.patch_item(item["id"], {"status": "sold"}, event="manual_status")
        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                fingerprint="normal-material", delivery_ciphertext="ciphertext",
            )
        self.assertEqual("sold_listing_immutable", raised.exception.code)


    def test_order_ref_cannot_change_and_first_order_facts_are_preserved(self):
        shop = store.save_shop({"name": "订单事实店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "order-goods", "name": "订单商品"}],
        )[0]
        item = store.add_item(source_id="local", account_id=111, email="order@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="order-material", delivery_ciphertext="ciphertext",
        )
        first = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=True, order_ref="order-first",
            order_amount=20, paid_at="2026-11-27T10:00:00+00:00",
        )
        second = store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="", sold=True, order_ref="",
            order_amount=99, paid_at="2026-11-27T11:00:00+00:00",
        )
        self.assertEqual("order-first", second["order_ref"])
        self.assertEqual(first["order_amount"], second["order_amount"])
        self.assertEqual(first["paid_at"], second["paid_at"])
        with self.assertRaises(SalesError) as raised:
            store.confirm_inventory(
                item["id"], shop_id=shop["id"], product_id=product["id"],
                external_inventory_id="", sold=True, order_ref="order-other",
            )
        self.assertEqual("order_ref_conflict", raised.exception.code)
