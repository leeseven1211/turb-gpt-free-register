"""验证撤销销售时的外部事实核验与保留历史。"""
from __future__ import annotations

import logging
from unittest.mock import patch

from flask import Flask

from core.sales import matching, service, store
from core.sales.errors import SalesError
from tests.sales import test_sales_service as fixtures
from tests.support_pg import PostgresTestCase
from webui.auth import init_auth, register_auth_routes
from webui.routes.sales import create_sales_blueprint
from webui.runtime import WebUIContext


class SalesReleaseTests(PostgresTestCase):
    setUp = fixtures.SalesServiceTests.setUp
    _patch = fixtures.SalesServiceTests._patch
    _add = fixtures.SalesServiceTests._add
    _submit = fixtures.SalesServiceTests._submit
    _execute = fixtures.SalesServiceTests._execute

    def _listed(self, *, archived=False):
        item_id, = self._add("local", 17)
        line = self.local.rows[17]["delivery_line"]
        store.freeze_listing(
            item_id, shop_id=self.shop["id"], product_id=self.product["id"],
            fingerprint=matching.fingerprint(line), delivery_ciphertext=service._encrypt(line),
            binding=service.binding(self.shop, self.product),
        )
        store.confirm_inventory(
            item_id, shop_id=self.shop["id"], product_id=self.product["id"],
            external_inventory_id="201", archive=False,
        )
        store.patch_item(item_id, {"archived": archived, "archive_pending": False})
        return item_id

    def test_release_hides_item_retains_events_and_reads_current_source_archive(self):
        item_id = self._listed(archived=True)
        original = store.get_item(item_id, private=True)
        before = len(store.list_events(item_id))
        result = service.release_items([item_id])
        released = store.get_item(item_id, private=True)
        self.assertEqual(1, result["released_count"])
        self.assertEqual("released", released["sync_status"])
        self.assertIsNone(released["shop_id"])
        self.assertIsNone(released["product_id"])
        self.assertEqual("", released["external_inventory_id"])
        self.assertEqual({}, released["listing_binding"])
        self.assertEqual(original["fingerprint"], released["fingerprint"])
        self.assertIsNone(released["delivery_ciphertext"])
        self.assertFalse(released["archived"])
        self.assertFalse(released["archive_pending"])
        self.assertEqual(0, store.list_items()["total"])
        self.assertEqual({"all": 0, "for_sale": 0, "listed": 0, "sold": 0}, store.list_items()["counts"])
        self.assertEqual(before + 1, len(store.list_events(item_id)))
        event = store.list_events(item_id)[-1]
        self.assertEqual("released", event["event"])
        self.assertEqual("201", event["changes"]["external_inventory_id"])
        self.assertEqual(original["listing_binding"], event["changes"]["listing_binding"])
        self.assertEqual([], self.local.archive_calls)
        self.assertEqual(1, service.release_items([item_id])["released_count"])
        self.assertEqual(before + 1, len(store.list_events(item_id)))
        self.assertEqual([item_id], self._add("local", 17))
        self.assertEqual(0, store.list_items()["total"])

    def test_released_fingerprint_blocks_history_takeover_and_all_listing_mutations(self):
        item_id = self._listed()
        service.release_items([item_id])
        line = self.local.rows[17]["delivery_line"]
        self.merchant.add_stock(line)
        synced = service.execute_sync(self.shop["id"])
        self.assertEqual(0, synced["failed_count"])
        self.assertEqual(0, synced["listed_count"])
        self.assertEqual("released", store.get_item(item_id)["sync_status"])
        changed = service.change_status({"item_ids": [item_id], "status": "listed"})
        self.assertEqual("sales_item_released", changed["items"][0]["error_code"])
        submitted = self._submit(item_id)
        self.assertEqual("sales_item_released", submitted["items"][0]["error_code"])
        executed = self._execute(item_id)
        self.assertEqual("sales_item_released", executed["items"][0]["error_code"])
        for action in (
            lambda: store.patch_item(item_id, {"status": "listed"}),
            lambda: store.freeze_listing(item_id, shop_id=self.shop["id"], product_id=self.product["id"],
                                         fingerprint=matching.fingerprint(line), delivery_ciphertext="fixture"),
            lambda: store.confirm_inventory(item_id, shop_id=self.shop["id"], product_id=self.product["id"],
                                            external_inventory_id="201"),
        ):
            with self.assertRaises(SalesError) as rejected:
                action()
            self.assertEqual("sales_item_released", rejected.exception.code)
        self.assertEqual([], self.merchant.writes)

    def test_release_rejects_active_same_shop_task(self):
        item_id = self._listed()
        service.submit_sync(self.shop["id"])
        with patch.object(self.merchant, "inventory", side_effect=AssertionError("忙碌时不读平台")):
            result = service.release_items([item_id])
        self.assertEqual("sales_release_busy", result["items"][0]["error_code"])
        self.assertEqual("201", store.get_item(item_id)["external_inventory_id"])

    def test_release_rejects_platform_inventory_even_when_material_changed(self):
        item_id = self._listed()
        self.merchant.stock = [{"external_inventory_id": "201", "content": "changed", "status": "available"}]
        result = service.release_items([item_id])
        self.assertEqual("sales_release_inventory_present", result["items"][0]["error_code"])
        self.assertEqual("201", store.get_item(item_id)["external_inventory_id"])

    def test_release_rejects_remote_sale_and_local_zero_amount_order_evidence(self):
        item_id = self._listed()
        self.merchant.sales = [fixtures.order(self.local.rows[17]["delivery_line"])]
        remote = service.release_items([item_id])
        self.assertEqual("sales_release_sold", remote["items"][0]["error_code"])
        self.merchant.sales = []
        store.patch_item(item_id, {"order_amount": 0})
        local = service.release_items([item_id])
        self.assertEqual("sales_release_sold", local["items"][0]["error_code"])
        self.assertEqual("201", store.get_item(item_id)["external_inventory_id"])

    def test_release_rejects_material_already_associated_with_any_shop_order(self):
        item_id = self._listed()
        self.merchant.sales = [fixtures.order(self.local.rows[17]["delivery_line"],
                                              status="unpaid", goods_key="another-product")]
        result = service.release_items([item_id])
        self.assertEqual("sales_release_sold", result["items"][0]["error_code"])
        self.assertEqual("201", store.get_item(item_id)["external_inventory_id"])

    def test_release_does_not_restore_source_or_change_unrelated_archive(self):
        self.local.rows[17]["archived"] = True
        item_id = self._listed(archived=True)
        other, = self._add("oracle", 17)
        store.patch_item(other, {"archived": True})
        result = service.release_items([item_id])
        self.assertEqual(1, result["released_count"])
        self.assertTrue(self.local.rows[17]["archived"])
        self.assertTrue(store.get_item(item_id)["archived"])
        self.assertTrue(store.get_item(other)["archived"])
        self.assertEqual([], self.local.archive_calls)
        self.assertEqual([], self.remote.archive_calls)

    def test_release_requires_current_source_readback(self):
        item_id = self._listed()
        with patch.object(self.local, "accounts", side_effect=SalesError("source_timeout", "来源接口超时", 504)):
            result = service.release_items([item_id])
        self.assertEqual("source_timeout", result["items"][0]["error_code"])
        self.assertEqual("201", store.get_item(item_id)["external_inventory_id"])

    def test_released_history_still_prevents_rebinding_its_remote_source(self):
        item_id, = self._add("oracle", 17)
        service.release_items([item_id])
        with self.assertRaises(SalesError) as rejected:
            service.save_source({"id": "oracle", "base_url": "https://another.example.test"})
        self.assertEqual("source_identity_immutable", rejected.exception.code)
        self.assertEqual("https://oracle.example.test", store.get_source("oracle")["base_url"])

    def test_release_api_authentication_validation_and_public_result(self):
        app = Flask(__name__)
        init_auth(app, auth_code="fixture-auth")
        register_auth_routes(app)
        app.register_blueprint(create_sales_blueprint(WebUIContext(app=app, logger=logging.getLogger(__name__))))
        client = app.test_client()
        headers = {"X-Auth-Code": "fixture-auth"}
        item_id = self._listed()
        self.assertEqual(401, client.post("/api/sales/items/release", json={"item_ids": [item_id]}).status_code)
        invalid = client.post("/api/sales/items/release", headers=headers, json={"item_ids": []})
        self.assertEqual(400, invalid.status_code)
        rejected = client.post("/api/sales/items/release", headers=headers,
                               json={"item_ids": [item_id], "archived": False})
        self.assertEqual(400, rejected.status_code)
        response = client.post("/api/sales/items/release", headers=headers, json={"item_ids": [item_id]})
        self.assertEqual(200, response.status_code)
        self.assertEqual(1, response.json["released_count"])
        self.assertEqual("released", response.json["items"][0]["status"])
        body = response.get_data(as_text=True)
        self.assertNotIn("fixture-password", body)
        self.assertNotIn("fingerprint", body)
        self.assertNotIn("delivery_ciphertext", body)
