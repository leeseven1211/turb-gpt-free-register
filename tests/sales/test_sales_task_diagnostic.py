"""销售运行使用真实上架和回读分支，不发送网络请求。"""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from core.operations.diagnostics import normalize_diagnostic
from core.sales import jobs, runtime, service
from core.sales.errors import SalesError


class SalesTaskDiagnosticTests(TestCase):
    def test_failed_import_and_failed_readback_keep_both_current_causes(self):
        for failed_read in ("inventory", "orders"):
            with self.subTest(failed_read=failed_read):
                self._assert_two_current_causes(failed_read)

    def _assert_two_current_causes(self, failed_read):
        item = {"id": 7, "status": "prepared", "sync_status": "pending", "listing_binding": "frozen"}
        shop = {"id": 3}
        product = {"id": 4, "external_product_id": "product"}
        context = SimpleNamespace(run={"data": {"action": "list", "shop_id": 3, "product_id": 4, "item_chunks": [[7]]}},
                                  report=Mock(), checkpoint=Mock())
        trace = []

        def import_inventory(product_id, lines):
            trace.append(("write", product_id, tuple(lines)))
            raise SalesError("shop_auth_invalid", "平台业务鉴权失败", 401)

        def failed_response():
            raise SalesError("shop_http_error", "接口请求失败", 502) from HTTPError(
                "https://example.test/synthetic", 502, "synthetic", {}, None,
            )

        def inventory(product_id):
            trace.append(("inventory", product_id))
            if failed_read == "inventory":
                failed_response()
            return []

        def orders():
            trace.append(("orders",))
            failed_response()

        def execute_listing(_shop_id, _product_id, _item_ids):
            results = {}
            adapter = SimpleNamespace(import_inventory=import_inventory, inventory=inventory, orders=orders)
            service._import_missing([item], shop, product, adapter, results)
            return service._summary(list(results.values()))

        with (
            patch.object(runtime, "_check_payload_owner"),
            patch.object(service, "execute_listing", side_effect=execute_listing),
            patch.object(jobs, "transaction", side_effect=nullcontext),
            patch.object(service, "_same_shop"), patch.object(service, "_same_product"),
            patch.object(service.store, "get_item", return_value=item),
            patch.object(service, "_frozen_material", return_value="synthetic-line"),
            patch.object(service, "_record_listing_error", side_effect=lambda row, _shop, _product, exc: service._result(row["id"], error=exc)),
        ):
            result = runtime._execute(context)
        expected = [("write", "product", ("synthetic-line",)), ("inventory", "product")]
        if failed_read == "orders":
            expected.append(("orders",))
        self.assertEqual(expected, trace)
        self.assertEqual("failed", result.status)
        self.assertEqual("shop_http_error", result.summary["error_code"])
        diagnostic = normalize_diagnostic(
            context={"task_type": "sales_sync", "run_id": 4, "status": result.status},
            observation=result.diagnostic, evidence=[], legacy={"result_summary": result.summary},
        )
        read = diagnostic["primary"]
        failed_operation = {"inventory": "sales_inventory_readback", "orders": "sales_orders_query"}[failed_read]
        self.assertEqual(failed_operation, (read["location"] or {}).get("operation"))
        self.assertEqual(502, read["evidence"]["http_status"])
        self.assertEqual(1, len(diagnostic["issues"]))
        write = diagnostic["issues"][0]
        self.assertEqual("sales_inventory_import", write["location"]["operation"])
        self.assertEqual("shop_auth_invalid", write["reason_code"])
        self.assertNotIn("http_status", write["evidence"])
        self.assertEqual([], diagnostic["related_causes"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("unconfirmed", actions["sales_inventory_import"]["business_result"])
        self.assertEqual("received", actions[failed_operation]["response"])
        if failed_read == "orders":
            self.assertEqual("confirmed_success", actions["sales_inventory_readback"]["business_result"])
