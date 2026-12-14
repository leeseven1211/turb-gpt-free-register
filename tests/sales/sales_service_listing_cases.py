"""SalesServiceTests：listing 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import patch
from uuid import uuid4
from core.operations import task_gateway
from core.sales import service, store
from core.sales.errors import SalesError
from core.storage.operations import store as operations
from tests.sales.test_sales_service import PRODUCT, make_account, order


class SalesServiceListingCases:
    def test_same_request_returns_same_task_and_changed_intent_conflicts(self):
        local, = self._add("local", 17)
        remote, = self._add("oracle", 17)
        key = str(uuid4())

        first = self._submit(local, request_key=key)
        same = self._submit(local, request_key=key)
        with self.assertRaises(SalesError) as conflict:
            self._submit(remote, request_key=key)

        self.assertEqual(first["task_id"], same["task_id"])
        self.assertEqual("sales_request_conflict", conflict.exception.code)
        saved = operations.get_task(first["task_id"], include_events=False)
        self.assertIsNone(saved["account_id"])
        self.assertEqual("", saved["email_snapshot"])
        self.assertNotIn("fixture-password", repr(saved))
        self.assertIsNone(store.get_item(remote)["shop_id"])
        self.assertEqual([], self.merchant.writes)


    def test_submission_failure_rolls_back_frozen_material(self):
        remote, = self._add("oracle", 17)
        with patch.object(task_gateway, "submit_durable_operation", return_value={"accepted": False}):
            with self.assertRaises(SalesError):
                self._submit(remote)
        self.assertFalse(store.get_item(remote, private=True)["fingerprint"])
        self.assertEqual([], store.list_listing_pending())


    def test_lost_receipt_is_confirmed_by_readback_without_archiving_sources(self):
        local, = self._add("local", 17)
        remote, = self._add("oracle", 17)
        self._submit(remote)
        self.merchant.result_mode = "lost"

        self.assertEqual(1, self._execute(remote)["listed_count"])
        self.assertEqual(1, self._execute(remote)["listed_count"])
        self.assertEqual(1, len(self.merchant.writes))
        self.assertFalse(store.get_item(remote)["archived"])
        self.assertFalse(store.get_item(remote)["archive_pending"])
        self.assertFalse(store.get_item(local)["archived"])
        self.assertEqual([], self.remote.archive_calls)
        self.assertEqual([], self.local.archive_calls)


    def test_duplicate_response_confirms_only_readback_and_resumes_missing_intent(self):
        self.remote.rows[18] = make_account(18, "second@example.test")
        first, second = self._add("oracle", 17, 18)
        self._submit(first, second)
        self.merchant.result_mode = "partial"

        result = self._execute(first, second)
        self.assertEqual(1, result["listed_count"])
        self.assertEqual("listing_inventory_unconfirmed", result["items"][1]["error_code"])
        self.assertFalse(store.get_item(first)["archived"])
        self.assertFalse(store.get_item(second)["archived"])

        self.remote.rows[18]["delivery_line"] = make_account(18, "changed@example.test")["delivery_line"]
        self.merchant.result_mode = "duplicate"
        self.assertEqual(1, self._execute(second)["listed_count"])
        self.assertEqual([("101", [make_account(18, "second@example.test")["delivery_line"]])],
                         self.merchant.writes[1:])


    def test_incomplete_material_has_a_per_item_error_and_submit_keeps_other_account(self):
        self.remote.rows[18] = make_account(18, "missing@example.test", complete=False)
        good, incomplete = self._add("oracle", 17, 18)

        submitted = self._submit(good, incomplete)
        self.assertEqual("listing_material_incomplete", submitted["items"][1]["error_code"])
        self.assertFalse(store.get_item(incomplete, private=True)["fingerprint"])
        self.assertEqual(1, self._execute(good)["listed_count"])


    def test_history_uses_all_sources_then_requires_exact_material_with_unique_match(self):
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])
        self.local.rows[18] = dict(self.remote.rows[17], id=18)
        duplicate = service.execute_sync(self.shop["id"])
        self.assertEqual("source_match_ambiguous", duplicate["items"][0]["error_code"])
        self.assertEqual(0, store.list_items()["total"])

        self.local.rows[18]["delivery_line"] = "remote@example.test----different----FIXTURE2FA"
        self.local.search_failure = True
        unavailable = service.execute_sync(self.shop["id"])
        self.assertEqual("source_match_unavailable", unavailable["items"][0]["error_code"])
        self.assertEqual(0, store.list_items()["total"])

        self.local.search_failure = False
        self.assertEqual(1, service.execute_sync(self.shop["id"])["listed_count"])
        matched = store.list_items()["items"][0]
        self.assertEqual("oracle", matched["source_id"])
        self.assertFalse(matched["archive_pending"])
        self.assertEqual([], self.remote.archive_calls)


    def test_sync_ignores_unmanaged_redemption_product_and_syncs_account_order(self):
        line = self.remote.rows[17]["delivery_line"]
        self.merchant.add_stock(line)
        self.merchant.sales[:] = [order(line)]
        code_product = dict(PRODUCT, external_product_id="102", goods_key="code-goods", name="兑换码")
        codes = [{"external_inventory_id": f"code-{number}", "content": f"FIXTURE-CODE-{number}",
                  "status": "available"} for number in range(9)]
        account_inventory = self.merchant.inventory
        with (
            patch.object(self.merchant, "products", return_value=[PRODUCT, code_product]),
            patch.object(self.merchant, "inventory", side_effect=lambda product_id:
                         codes if product_id == "102" else account_inventory(product_id)),
        ):
            result = service.execute_sync(self.shop["id"])
            repeated = service.execute_sync(self.shop["id"])

        for summary in (result, repeated):
            self.assertEqual(0, summary["failed_count"])
            self.assertEqual(1, summary["sold_count"])
            self.assertEqual(1, summary["total"])
        item, = store.list_items()["items"]
        self.assertEqual("fixture-order", item["order_ref"])
        self.assertEqual("201", item["external_inventory_id"])
        self.assertEqual([], self.merchant.writes)
        self.assertEqual([], self.remote.archive_calls)


    def test_sync_with_only_unmanaged_codes_does_not_query_sources(self):
        self.merchant.add_stock("FIXTURE-REDEMPTION-CODE")
        with patch.object(service, "account_source", side_effect=AssertionError("兑换码不查询账号来源")):
            summary = service.execute_sync(self.shop["id"])

        self.assertEqual(0, summary["failed_count"])
        self.assertEqual(0, summary["total"])
        self.assertEqual(0, store.list_items()["total"])
        self.assertEqual([], self.merchant.writes)


    def test_sync_keeps_invalid_material_errors_for_new_account_product(self):
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])
        self.merchant.add_stock("missing@example.test----fixture-password")

        summary = service.execute_sync(self.shop["id"])

        self.assertEqual(1, summary["listed_count"])
        self.assertEqual(1, summary["failed_count"])
        self.assertEqual("listing_material_incomplete", summary["error_code"])
        self.assertEqual("202", summary["items"][0]["external_inventory_id"])


    def test_sync_keeps_invalid_material_errors_for_bound_product_with_new_inventory_id(self):
        remote, = self._add("oracle", 17)
        self._submit(remote)
        self.merchant.add_stock("FIXTURE-INCOMPLETE")

        summary = service.execute_sync(self.shop["id"])

        self.assertEqual(1, summary["failed_count"])
        self.assertEqual("listing_material_incomplete", summary["error_code"])
        self.assertEqual("201", summary["items"][0]["external_inventory_id"])
        self.assertEqual("pending", store.get_item(remote)["sync_status"])


    def test_sync_keeps_invalid_material_error_for_reused_bound_inventory_id(self):
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])
        service.execute_sync(self.shop["id"])
        code_product = dict(PRODUCT, external_product_id="102", goods_key="code-goods", name="兑换码")
        with (
            patch.object(self.merchant, "products", return_value=[PRODUCT, code_product]),
            patch.object(self.merchant, "inventory", side_effect=lambda product_id:
                         [{"external_inventory_id": "201", "content": "FIXTURE-CODE", "status": "available"}]
                         if product_id == "102" else []),
        ):
            summary = service.execute_sync(self.shop["id"])

        self.assertEqual(1, summary["failed_count"])
        self.assertEqual("listing_material_incomplete", summary["error_code"])
        self.assertEqual("201", summary["items"][0]["external_inventory_id"])
        self.assertEqual(1, store.list_items()["total"])


    def test_failed_source_constructor_leaves_unmatched_row_and_keeps_existing_mapping(self):
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])
        service.execute_sync(self.shop["id"])
        known, = store.list_items()["items"]
        self.local.rows[18] = make_account(18, "other@example.test")
        self.merchant.add_stock(self.local.rows[18]["delivery_line"])
        self.merchant.stock[0]["status"] = "sold"

        def source_factory(source):
            if source["id"] == "oracle":
                raise SalesError("source_auth_missing", "来源未配置授权码", 503)
            return self.local

        self._patch(service, "account_source", source_factory)
        summary = service.execute_sync(self.shop["id"])

        self.assertEqual("source_match_unavailable", summary["error_code"])
        self.assertEqual("sold", store.get_item(known["id"])["status"])
        self.assertEqual(1, store.list_items()["total"])
