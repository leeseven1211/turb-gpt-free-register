"""库存去重维护命令使用模拟店铺和隔离 PostgreSQL 验证。"""
from copy import deepcopy
from unittest.mock import patch

from core.sales import service, store
from core.sales.errors import SalesError
from tests.sales import test_sales_service as fixtures
from tests.support_pg import PostgresTestCase
from tools.migrations import reconcile_sales_inventory as maintenance


class SalesInventoryMaintenanceTests(PostgresTestCase):
    _patch = fixtures.SalesServiceTests._patch

    def setUp(self):
        fixtures.SalesServiceTests.setUp(self)
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])
        service.execute_sync(self.shop["id"])
        self.item_id = store.list_items()["items"][0]["id"]
        self.target_data = dict(fixtures.PRODUCT, external_product_id="102", goods_key="target-goods", name="保留商品")
        self.target = store.replace_products(self.shop["id"], [fixtures.PRODUCT, self.target_data])[1]
        self.stock = {"101": deepcopy(self.merchant.stock), "102": deepcopy(self.merchant.stock)}
        self.stock["101"].append({"external_inventory_id": "202", "content": "无关兑换码", "status": "available"})
        self.stock["102"][0]["external_inventory_id"] = "301"
        self.withdrawals = []
        self._patch(self.merchant, "products", lambda: [fixtures.PRODUCT, self.target_data])
        self._patch(self.merchant, "inventory", lambda product_id: deepcopy(self.stock[product_id]))
        self.enterContext(patch.object(self.merchant, "_request", self._withdraw, create=True))
        self.manifest = {"shop_id": self.shop["id"], "retain_product_id": self.target["id"],
                         "remove_product_id": self.product["id"], "moves": [
                             {"item_id": self.item_id, "from_inventory_id": "201", "to_inventory_id": "301"},
                         ]}

    def _withdraw(self, path, body):
        self.assertEqual("/merchantApi/goodsCardStorage/delete", path)
        self.withdrawals.append(dict(body))
        key = str(body["goods_id"])
        self.stock[key] = [row for row in self.stock[key] if row["external_inventory_id"] != str(body["id"])]
        return {"code": 1}

    def test_preview_keeps_platform_and_mapping_unchanged(self):
        result = maintenance.reconcile(self.manifest)

        self.assertFalse(result["applied"])
        self.assertEqual({"retain": 1, "remove": 2}, result["available_before"])
        self.assertEqual([], self.withdrawals)
        self.assertEqual(self.product["id"], store.get_item(self.item_id)["product_id"])

    def test_apply_withdraws_duplicate_and_reconciles_mapping_idempotently(self):
        original = store.get_item(self.item_id, private=True)

        result = maintenance.reconcile(self.manifest, apply=True)
        repeated = maintenance.reconcile(self.manifest, apply=True)

        self.assertTrue(result["applied"])
        self.assertTrue(repeated["applied"])
        self.assertEqual([{"goods_id": 101, "id": 201}], self.withdrawals)
        saved = store.get_item(self.item_id, private=True)
        self.assertEqual(self.target["id"], saved["product_id"])
        self.assertEqual("301", saved["external_inventory_id"])
        for key in ("fingerprint", "delivery_ciphertext", "source_id", "account_id", "archived", "status"):
            self.assertEqual(original[key], saved[key])
        self.assertEqual([], self.remote.archive_calls)

    def test_apply_rejects_sold_material_before_any_withdrawal(self):
        self.merchant.sales[:] = [fixtures.order(self.remote.rows[17]["delivery_line"], goods_key="target-goods")]

        with self.assertRaises(SalesError) as caught:
            maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("sales_release_sold", caught.exception.code)
        self.assertEqual([], self.withdrawals)

    def test_apply_rejects_changed_material_and_keeps_platform_unchanged(self):
        self.stock["102"][0]["content"] = "other@example.test----password----KEY"

        with self.assertRaises(SalesError) as caught:
            maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("listing_material_changed", caught.exception.code)
        self.assertEqual([], self.withdrawals)

    def test_apply_requires_retained_product_to_have_no_more_stock(self):
        self.stock["102"].extend([
            {"external_inventory_id": "302", "content": "兑换码二", "status": "available"},
            {"external_inventory_id": "303", "content": "兑换码三", "status": "available"},
        ])

        with self.assertRaises(SalesError) as caught:
            maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("listing_state_conflict", caught.exception.code)
        self.assertEqual([], self.withdrawals)

    def test_apply_rejects_active_sales_task_before_any_withdrawal(self):
        with patch.object(maintenance.jobs, "active_payloads", return_value=[{"shop_id": self.shop["id"]}]):
            with self.assertRaises(SalesError) as caught:
                maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("sales_release_busy", caught.exception.code)
        self.assertEqual([], self.withdrawals)

    def test_lost_withdrawal_receipt_is_verified_without_resending_write(self):
        def lost_receipt(path, body):
            self._withdraw(path, body)
            raise SalesError("shop_timeout", "模拟撤库存回执丢失", 504)

        with patch.object(self.merchant, "_request", lost_receipt):
            result = maintenance.reconcile(self.manifest, apply=True)

        self.assertTrue(result["applied"])
        self.assertEqual(1, len(self.withdrawals))
        self.assertEqual(self.target["id"], store.get_item(self.item_id)["product_id"])

    def test_changed_target_after_withdrawal_keeps_mapping_and_can_resume(self):
        original_line = self.stock["102"][0]["content"]

        def changed_target(path, body):
            response = self._withdraw(path, body)
            self.stock["102"][0]["content"] = "changed@example.test----password----KEY"
            return response

        with patch.object(self.merchant, "_request", changed_target):
            with self.assertRaises(SalesError) as caught:
                maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("listing_material_changed", caught.exception.code)
        self.assertEqual(self.product["id"], store.get_item(self.item_id)["product_id"])
        self.stock["102"][0]["content"] = original_line
        result = maintenance.reconcile(self.manifest, apply=True)
        self.assertTrue(result["applied"])
        self.assertEqual(1, len(self.withdrawals))
        self.assertEqual(self.target["id"], store.get_item(self.item_id)["product_id"])

    def test_missing_old_id_with_same_material_under_another_id_is_not_withdrawn(self):
        self.stock["101"][0]["external_inventory_id"] = "299"

        with self.assertRaises(SalesError) as caught:
            maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("listing_inventory_conflict", caught.exception.code)
        self.assertEqual([], self.withdrawals)
        self.assertEqual(self.product["id"], store.get_item(self.item_id)["product_id"])

    def test_other_local_mapping_is_rejected_before_any_withdrawal(self):
        other = store.add_item(source_id="local", account_id=17, email="local@example.test")
        store.freeze_listing(other["id"], shop_id=self.shop["id"], product_id=self.target["id"],
                             fingerprint="other-material", delivery_ciphertext="ciphertext")
        store.confirm_inventory(other["id"], shop_id=self.shop["id"], product_id=self.target["id"],
                                external_inventory_id="301", archive=False)

        with self.assertRaises(SalesError) as caught:
            maintenance.reconcile(self.manifest, apply=True)

        self.assertEqual("external_inventory_conflict", caught.exception.code)
        self.assertEqual([], self.withdrawals)
