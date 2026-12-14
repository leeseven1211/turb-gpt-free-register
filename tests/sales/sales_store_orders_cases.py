"""SalesStoreTests：orders 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from tests.storage_support import sales_transaction_scenarios
from core.sales import store
try:
    from core.sales.errors import SalesError
except ModuleNotFoundError:
    from core.sales.store import SalesError


class SalesStoreOrdersCases:
    def test_reconcile_inventory_preserves_account_material_and_non_target_state(self):
        _, item, request = self._reconcile_inventory_fixture()
        store.patch_item(item["id"], {
            "archived": True, "archive_pending": True, "archive_owner_id": "原归档归属",
            "channel": "原渠道", "price": 7, "note": "原备注",
            "error_code": "listing_fingerprint_conflict", "error_message": "原冲突",
        })
        before = store.get_item(item["id"], private=True)
        event_count = len(store.list_events(item["id"]))

        result = store.reconcile_inventory_target(item["id"], **request)

        after = store.get_item(item["id"], private=True)
        for field in before.keys() - {
            "product_id", "external_inventory_id", "listing_binding", "error_code", "error_message",
            "updated_at", "product_name", "product_price",
        }:
            self.assertEqual(before[field], after[field], field)
        self.assertEqual(request["product_id"], after["product_id"])
        self.assertEqual("inventory-target", after["external_inventory_id"])
        self.assertEqual(request["binding"], after["listing_binding"])
        self.assertEqual("", after["error_code"])
        self.assertEqual("", after["error_message"])
        self.assertNotIn("fingerprint", result)
        self.assertNotIn("delivery_ciphertext", result)
        events = store.list_events(item["id"])
        self.assertEqual(event_count + 1, len(events))
        self.assertEqual("inventory_target_reconciled", events[-1]["event"])
        self.assertEqual({
            "from_product_id": request["expected_product_id"], "from_external_inventory_id": "inventory-old",
            "to_product_id": request["product_id"], "to_external_inventory_id": "inventory-target",
        }, events[-1]["changes"])


    def test_reconcile_inventory_rejects_changed_expected_snapshot_without_writes(self):
        _, item, request = self._reconcile_inventory_fixture()
        before = store.get_item(item["id"], private=True)
        events = store.list_events(item["id"])
        for field, value in (
            ("expected_product_id", request["product_id"]),
            ("expected_inventory_id", "another-inventory"),
            ("expected_fingerprint", "another-material"),
        ):
            with self.subTest(field=field), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, field: value})
            self.assertEqual("listing_intent_changed", raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))
            self.assertEqual(events, store.list_events(item["id"]))


    def test_reconcile_inventory_requires_listed_idle_and_unreleased(self):
        for index, (status, sync_status, error_code) in enumerate((
            ("for_sale", "idle", "listing_intent_active"),
            ("listed", "pending", "listing_intent_active"),
            ("listed", "paused", "listing_intent_active"),
            ("sold", "idle", "sales_release_sold"),
            ("listed", "released", "sales_item_released"),
        )):
            _, item, request = self._reconcile_inventory_fixture(920 + index)
            store.patch_item(item["id"], {"status": status, "sync_status": sync_status})
            before = store.get_item(item["id"], private=True)
            events = store.list_events(item["id"])
            with self.subTest(status=status, sync_status=sync_status), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **request)
            self.assertEqual(error_code, raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))
            self.assertEqual(events, store.list_events(item["id"]))


    def test_reconcile_inventory_rejects_every_order_evidence_including_zero_amount(self):
        for index, evidence in enumerate((
            {"order_ref": "order-existing"}, {"order_amount": 0}, {"order_status": "paid"},
            {"paid_at": "2026-12-01T10:00:00+00:00"}, {"sold_at": "2026-12-01T10:00:00+00:00"},
        )):
            _, item, request = self._reconcile_inventory_fixture(930 + index)
            store.patch_item(item["id"], evidence)
            before = store.get_item(item["id"], private=True)
            with self.subTest(evidence=evidence), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **request)
            self.assertEqual("sales_release_sold", raised.exception.code)
            self.assertEqual(before, store.get_item(item["id"], private=True))


    def test_reconcile_inventory_rejects_foreign_shop_product(self):
        _, item, request = self._reconcile_inventory_fixture()
        other_shop = store.save_shop({"name": "其他店铺", "external_shop_id": "other-merchant"})
        other = store.replace_products(other_shop["id"], [
            {"external_product_id": "foreign-goods", "goods_key": "foreign-key", "name": "其他店铺商品"},
        ])[0]
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **{**request, "product_id": other["id"]})
        self.assertEqual("product_shop_mismatch", raised.exception.code)
        self.assertEqual(item, store.get_item(item["id"], private=True))


    def test_reconcile_inventory_validates_complete_current_shop_product_binding(self):
        _, item, request = self._reconcile_inventory_fixture()
        bindings = [None, {}, {**request["binding"], "extra": "value"}]
        bindings.extend({**request["binding"], field: "wrong"} for field in request["binding"])
        for binding in bindings:
            with self.subTest(binding=binding), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, "binding": binding})
            self.assertEqual("listing_target_changed", raised.exception.code)
            self.assertEqual(item, store.get_item(item["id"], private=True))


    def test_reconcile_inventory_rejects_inventory_already_bound_to_another_item(self):
        shop, item, request = self._reconcile_inventory_fixture()
        other = store.add_item(source_id="local", account_id=911, email="inventory-conflict@example.test")
        store.freeze_listing(
            other["id"], shop_id=shop["id"], product_id=request["product_id"],
            fingerprint="other-material", delivery_ciphertext="其他密文",
        )
        store.confirm_inventory(
            other["id"], shop_id=shop["id"], product_id=request["product_id"],
            external_inventory_id="inventory-target", archive=False,
        )
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **request)
        self.assertEqual("external_inventory_conflict", raised.exception.code)
        self.assertEqual(item, store.get_item(item["id"], private=True))


    def test_reconcile_inventory_retry_is_idempotent_but_still_checks_fingerprint(self):
        _, item, request = self._reconcile_inventory_fixture()
        first = store.reconcile_inventory_target(item["id"], **request)
        events = store.list_events(item["id"])
        second = store.reconcile_inventory_target(item["id"], **request)
        self.assertEqual(first, second)
        self.assertEqual(events, store.list_events(item["id"]))
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"], **{**request, "expected_fingerprint": "wrong"})
        self.assertEqual("listing_intent_changed", raised.exception.code)


    def test_reconcile_inventory_joins_caller_transaction_and_rolls_back_event(self):
        _, item, request = self._reconcile_inventory_fixture()
        events = store.list_events(item["id"])
        observations = []
        with self.assertRaisesRegex(RuntimeError, "回滚维护事务"):
            sales_transaction_scenarios.reconcile_inventory_then_fail(item["id"], request, observations)
        self.assertEqual(request["product_id"], observations[0])
        self.assertEqual(item, store.get_item(item["id"], private=True))
        self.assertEqual(events, store.list_events(item["id"]))


    def test_reconcile_inventory_rejects_missing_item_and_empty_inventory_identifiers(self):
        _, item, request = self._reconcile_inventory_fixture()
        with self.assertRaises(SalesError) as raised:
            store.reconcile_inventory_target(item["id"] + 10000, **request)
        self.assertEqual("item_not_found", raised.exception.code)
        for field in ("expected_inventory_id", "expected_fingerprint", "external_inventory_id"):
            with self.subTest(field=field), self.assertRaises(SalesError) as raised:
                store.reconcile_inventory_target(item["id"], **{**request, field: ""})
            self.assertEqual("invalid_field", raised.exception.code)
