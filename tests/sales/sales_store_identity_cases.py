"""SalesStoreTests：identity 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from decimal import Decimal
from unittest.mock import patch
from tests.storage_support import sales_transaction_scenarios
from core.sales import service, store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    from core.sales.store import SalesError


class SalesStoreIdentityCases:
    def test_source_account_identity_allows_same_account_id_across_sources_and_is_idempotent(self):
        first = store.add_item(source_id="local", account_id=7, email="local@example.test")
        other = store.add_item(source_id="oracle", account_id=7, email="remote@example.test")

        self.assertNotEqual(first["id"], other["id"])
        same = store.add_item(source_id="local", account_id=7, email="local@example.test")
        self.assertEqual(first["id"], same["id"])
        self.assertEqual(2, store.list_items()["total"])


    def test_private_material_is_not_in_public_projection(self):
        item = store.add_item(
            source_id="local",
            account_id=8,
            email="private@example.test",
        )
        shop = store.save_shop({"name": "私有材料店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "private-goods", "name": "私有商品"}],
        )[0]
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="fingerprint-a",
            delivery_ciphertext="ciphertext-a",
        )

        public = store.get_item(item["id"])
        private = store.get_item(item["id"], private=True)
        self.assertNotIn("fingerprint", public)
        self.assertNotIn("delivery_ciphertext", public)
        self.assertEqual("fingerprint-a", private["fingerprint"])
        self.assertEqual("ciphertext-a", private["delivery_ciphertext"])


    def test_fingerprint_is_globally_unique_even_for_different_shops(self):
        first = store.add_item(source_id="local", account_id=9, email="a@example.test")
        second = store.add_item(source_id="oracle", account_id=9, email="b@example.test")
        shop = store.save_shop({"name": "冲突测试店铺"})
        product = store.replace_products(
            shop["id"],
            [{"external_product_id": "conflict-goods", "name": "冲突商品"}],
        )[0]
        store.freeze_listing(
            first["id"],
            shop_id=shop["id"],
            product_id=product["id"],
            fingerprint="same-material",
            delivery_ciphertext="ciphertext-a",
        )

        with self.assertRaises(SalesError) as raised:
            store.freeze_listing(
                second["id"],
                shop_id=shop["id"],
                product_id=product["id"],
                fingerprint="same-material",
                delivery_ciphertext="ciphertext-b",
            )
        self.assertEqual("listing_fingerprint_conflict", raised.exception.code)


    def test_shop_product_snapshot_and_external_inventory_are_scoped_to_shop(self):
        shop = store.save_shop({"name": "小铺", "external_shop_id": "merchant-1"})
        products = store.replace_products(
            shop["id"],
            [
                {
                    "external_product_id": "goods-1",
                    "goods_key": "key-1",
                    "name": "商品一",
                    "status": "active",
                    "price": 20,
                },
                {
                    "external_product_id": "goods-2",
                    "goods_key": "key-2",
                    "name": "商品二",
                    "price": Decimal("30.50"),
                },
            ],
        )
        self.assertEqual(2, len(products))
        self.assertEqual(2, len(store.list_products(shop["id"])))
        replacement = store.replace_products(
            shop["id"],
            [{"external_product_id": "goods-1", "goods_key": "key-1", "name": "商品一改名", "price": 20}],
        )
        self.assertEqual(2, len(replacement))
        statuses = {row["external_product_id"]: row["status"] for row in store.list_products(shop["id"])}
        self.assertEqual("unavailable", statuses["goods-2"])

        item = store.add_item(source_id="local", account_id=10, email="inventory@example.test")
        store.freeze_listing(
            item["id"],
            shop_id=shop["id"],
            product_id=products[0]["id"],
            fingerprint="inventory-material",
            delivery_ciphertext="ciphertext",
        )
        confirmed = store.confirm_inventory(
            item["id"],
            shop_id=shop["id"],
            product_id=products[0]["id"],
            external_inventory_id="inventory-1",
        )
        self.assertEqual("listed", confirmed["status"])
        self.assertEqual("inventory-1", confirmed["external_inventory_id"])
        self.assertEqual(20.0, store.get_item(item["id"])["product_price"])


    def test_bound_product_ids_uses_only_current_shop_item_bindings(self):
        shop = store.save_shop({"name": "受管商品店铺"})
        first, archived, unbound = store.replace_products(
            shop["id"],
            [
                {"external_product_id": "bound-goods", "name": "已绑定商品"},
                {"external_product_id": "archived-goods", "name": "来源已归档商品"},
                {"external_product_id": "unbound-goods", "name": "仅缓存目录商品"},
            ],
        )
        other_shop = store.save_shop({"name": "另一受管店铺"})
        other_product = store.replace_products(
            other_shop["id"],
            [{"external_product_id": "bound-goods", "name": "另一店铺商品"}],
        )[0]
        self.assertEqual(set(), store.bound_product_ids(shop["id"]))

        for account_id, source_id, target_shop, product in (
            (21, "local", shop, first),
            (22, "local", shop, first),
            (23, "oracle", shop, archived),
            (24, "local", other_shop, other_product),
        ):
            item = store.add_item(
                source_id=source_id, account_id=account_id,
                email=f"bound-{account_id}@example.test",
            )
            store.freeze_listing(
                item["id"], shop_id=target_shop["id"], product_id=product["id"],
                fingerprint=f"bound-material-{account_id}", delivery_ciphertext="ciphertext",
            )
            if product["id"] == archived["id"]:
                store.patch_item(item["id"], {"archived": True})

        item = store.add_item(source_id="local", account_id=25, email="unbound@example.test")
        store.patch_item(item["id"], {"shop_id": shop["id"]})
        self.assertEqual(
            {first["id"], archived["id"]}, sales_transaction_scenarios.bound_products_in_transaction(shop["id"]),
        )
        self.assertEqual({other_product["id"]}, store.bound_product_ids(other_shop["id"]))
        self.assertNotIn(unbound["id"], store.bound_product_ids(shop["id"]))


    def test_delete_empty_shop_hard_deletes_products(self):
        shop = store.save_shop({"name": "空店铺"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "delete-goods", "name": "待删除商品"}],
        )[0]

        with patch.object(service, "executor_id", return_value="local"):
            result = service.delete_shop(shop["id"])

        self.assertEqual(
            {"shop_id": shop["id"], "deleted": True, "archived": False},
            result,
        )
        self.assertIsNone(store.get_shop(shop["id"]))
        self.assertIsNone(store.get_product(product["id"]))
        self.assertNotIn(shop["id"], [row["id"] for row in store.list_shops()])


    def test_delete_shop_with_history_archives_shop_and_preserves_sales_history(self):
        shop = store.save_shop({"name": "历史店铺"})
        product = store.replace_products(
            shop["id"], [{"external_product_id": "history-goods", "name": "历史商品", "price": 39.5}],
        )[0]
        item = store.add_item(source_id="local", account_id=501, email="history-delete@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            fingerprint="history-delete-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=product["id"],
            external_inventory_id="history-delete-inventory", sold=True,
            order_ref="history-delete-order", order_amount=39.5,
            paid_at="2026-11-30T10:00:00+00:00",
        )

        with patch.object(service, "executor_id", return_value="local"):
            result = service.delete_shop(shop["id"])
            repeated = service.delete_shop(shop["id"])

        self.assertEqual(
            {"shop_id": shop["id"], "deleted": False, "archived": True},
            result,
        )
        self.assertEqual(result, repeated)
        archived_shop = store.get_shop(shop["id"])
        self.assertFalse(archived_shop["enabled"])
        self.assertIsNotNone(archived_shop["archived_at"])
        self.assertEqual([], [row["id"] for row in store.list_shops()])
        self.assertEqual(product["id"], store.get_product(product["id"])["id"])
        saved_item = store.get_item(item["id"])
        self.assertEqual(shop["id"], saved_item["shop_id"])
        self.assertEqual(product["id"], saved_item["product_id"])
        self.assertEqual(39.5, saved_item["order_amount"])
        self.assertEqual("history-delete-order", saved_item["order_ref"])
