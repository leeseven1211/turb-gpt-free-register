"""销售实体保持已有事务与 SQL 次数，普通读写必须经过 mapper。"""
from core.storage import records
from core.storage.sales import products, shops, sources
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class OrmSalesTests(PostgresTestCase):
    def setUp(self):
        records.init()
        sources.init()
        sources.get_source('local')

    def test_sales_crud_counts_and_product_upsert_have_no_per_row_lookup(self):
        with mapped_operations() as mapped, query_count() as count:
            source = sources.save_source({'id': 'synthetic', 'name': '合成来源'})
            self.assertEqual(source['name'], '合成来源')
            self.assertEqual(sources.get_source('synthetic'), source)
            shop = shops.save_shop({'name': '合成店铺'})
            rows = products.replace_products(shop['id'], [
                {'external_product_id': 'one', 'name': '中文'}, {'external_product_id': 'two'},
            ])
            self.assertEqual(len(rows), 2)
        self.assertEqual(count.count, 8)  # 1+1+1+(1+2+1+1)，与旧 SQL 相同。
        self.assertIn('sales_sources', mapped['write'])
        self.assertIn('sales_products', mapped['write'])
        self.assertIn('sales_shops', mapped['write'])
        self.assertEqual(mapped['select'].count('sales_products'), 1)
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with records.transaction() as connection:
                shops.patch_shop(shop['id'], {'name': '回滚名称'}, conn=connection)
                sources.save_source({'id': 'rolledback'}, conn=connection)
                raise RuntimeError('回滚')
        self.assertEqual(shops.get_shop(shop['id'])['name'], '合成店铺')
        self.assertIsNone(sources.get_source('rolledback'))

