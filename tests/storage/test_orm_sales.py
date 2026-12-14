"""销售实体保持已有事务与 SQL 次数，普通读写必须经过 mapper。"""

from core.storage.sales import products, shops, sources
from tests.storage_support import orm_domain_scenarios as probes
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase
from tests.storage_support import orm_sales_row_facts1


class OrmSalesTests(PostgresTestCase):
    def setUp(self):
        orm_sales_row_facts1.setUp_init_1()
        sources.init()
        sources.get_source("local")

    def test_sales_crud_counts_and_product_upsert_have_no_per_row_lookup(self):
        with mapped_operations() as mapped, query_count() as count:
            source = sources.save_source({"id": "synthetic", "name": "合成来源"})
            self.assertEqual(source["name"], "合成来源")
            self.assertEqual(sources.get_source("synthetic"), source)
            shop = shops.save_shop({"name": "合成店铺"})
            rows = products.replace_products(
                shop["id"],
                [
                    {"external_product_id": "one", "name": "中文"},
                    {"external_product_id": "two"},
                ],
            )
            self.assertEqual(len(rows), 2)
        self.assertEqual(count.count, 8)  # 1+1+1+(1+2+1+1)，与旧 SQL 相同。
        self.assertIn("sales_sources", mapped["write"])
        self.assertIn("sales_products", mapped["write"])
        self.assertIn("sales_shops", mapped["write"])
        self.assertEqual(mapped["select"].count("sales_products"), 1)
        with self.assertRaisesRegex(RuntimeError, "回滚"):
            probes.rollback_shop_and_source(shop["id"])
        self.assertEqual(shops.get_shop(shop["id"])["name"], "合成店铺")
        self.assertIsNone(sources.get_source("rolledback"))

    def test_listing_lifecycle_keeps_statement_counts_and_mapped_inventory_writes(self):
        from core.sales import store

        shop = store.save_shop({"name": "生命周期店铺"})
        product = store.replace_products(shop["id"], [{"external_product_id": "synthetic"}])[0]
        with mapped_operations() as mapped, query_count() as count:
            item = store.add_item(source_id="local", account_id=17, email="lifecycle@example.test")
        self.assertEqual(count.count, 4)
        self.assertIn("sales_items", mapped["write"])
        with mapped_operations() as mapped, query_count() as count:
            store.freeze_listing(
                item["id"],
                shop_id=shop["id"],
                product_id=product["id"],
                fingerprint="synthetic-fingerprint",
                delivery_ciphertext="synthetic-material",
            )
        self.assertEqual(count.count, 7)
        self.assertIn("sales_item_events", mapped["write"])
        with mapped_operations() as mapped, query_count() as count:
            confirmed = store.confirm_inventory(
                item["id"], shop_id=shop["id"], product_id=product["id"], external_inventory_id="synthetic-inventory"
            )
        self.assertEqual(count.count, 6)
        self.assertEqual(confirmed["status"], "listed")
        with query_count() as count:
            page = store.list_items()
        self.assertEqual(count.count, 3)
        self.assertEqual(page["total"], 1)
