# -*- coding: utf-8 -*-
"""销售 PostgreSQL 仓储的隔离测试。"""
from __future__ import annotations


from tests.support_pg import PostgresTestCase

from core.sales import store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    pass


from tests.sales.sales_store_identity_cases import SalesStoreIdentityCases
from tests.sales.sales_store_shops_cases import SalesStoreShopsCases
from tests.sales.sales_store_listing_cases import SalesStoreListingCases
from tests.sales.sales_store_orders_cases import SalesStoreOrdersCases

class SalesStoreTests(SalesStoreIdentityCases, SalesStoreShopsCases, SalesStoreListingCases, SalesStoreOrdersCases, PostgresTestCase):
    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        store.reset_ready()
        store.init()

    def setUp(self) -> None:
        super().setUp()
        store.reset_ready()
        store.init()
        store.save_source({"id": "oracle", "name": "Oracle", "kind": "remote"})


    def _reconcile_inventory_fixture(self, account_id=910):
        shop = store.save_shop({"name": f"库存归属校正店铺{account_id}", "external_shop_id": "merchant-reconcile"})
        old, target = store.replace_products(shop["id"], [
            {"external_product_id": "reconcile-old", "goods_key": "old-key", "name": "原商品", "price": 1},
            {"external_product_id": "reconcile-target", "goods_key": "target-key", "name": "目标商品", "price": 2},
        ])
        item = store.add_item(source_id="oracle", account_id=account_id, email=f"reconcile-{account_id}@example.test")
        store.freeze_listing(
            item["id"], shop_id=shop["id"], product_id=old["id"],
            fingerprint=f"reconcile-material-{account_id}", delivery_ciphertext="保留交付密文",
            binding={"external_shop_id": "merchant-reconcile", "external_product_id": "reconcile-old", "goods_key": "old-key"},
        )
        store.confirm_inventory(
            item["id"], shop_id=shop["id"], product_id=old["id"],
            external_inventory_id="inventory-old", archive=False,
        )
        return shop, store.get_item(item["id"], private=True), {
            "expected_product_id": old["id"], "expected_inventory_id": "inventory-old",
            "expected_fingerprint": f"reconcile-material-{account_id}",
            "product_id": target["id"], "external_inventory_id": "inventory-target",
            "binding": {"external_shop_id": "merchant-reconcile", "external_product_id": "reconcile-target", "goods_key": "target-key"},
        }
