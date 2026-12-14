"""使用模拟店铺和来源验证销售领域行为。"""
from __future__ import annotations

from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from cryptography.fernet import Fernet

from core.sales import service, store
from core.sales.errors import SalesError
from core.storage.operations import common, legacy_task_store, store as operations
from tests.support_pg import PostgresTestCase
from tests.storage_support import integration_lifecycle
from tests.storage_support import integration_private_facts


PRODUCT = {
    "external_product_id": "101", "goods_key": "fixture-goods",
    "name": "测试商品", "status": "active", "price": "20.00",
}


def make_account(account_id, email, *, archived=False, complete=True):
    return {
        "id": account_id, "email": email, "plan": "plus", "archived": archived,
        "delivery_line": email + "----fixture-password----" + ("FIXTURE2FA" if complete else ""),
    }


class FakeSource:
    def __init__(self, *accounts):
        self.rows = {account["id"]: account for account in accounts}
        self.archive_failure = False
        self.search_failure = False
        self.archive_calls = []

    def accounts(self, account_ids):
        return [dict(self.rows[i]) for i in account_ids if i in self.rows]

    def find_accounts(self, emails):
        if self.search_failure:
            raise SalesError("source_timeout", "来源接口超时", 504)
        return [dict(row) for row in self.rows.values() if row["email"].casefold() in emails]

    def archive(self, account_id):
        self.archive_calls.append(account_id)
        if self.archive_failure:
            raise SalesError("source_timeout", "来源接口超时", 504)
        self.rows[account_id]["archived"] = True
        return True


class FakeShop:
    def __init__(self):
        self.merchant = "fixture-merchant"
        self.product = dict(PRODUCT)
        self.stock = []
        self.sales = []
        self.writes = []
        self.result_mode = "ok"

    def check(self):
        return {"external_shop_id": self.merchant, "capabilities": {"inventory": True}}

    def products(self):
        return [dict(self.product)]

    def inventory(self, external_product_id):
        if external_product_id != self.product["external_product_id"]:
            raise SalesError("shop_product_not_found", "商品不存在", 404)
        return [dict(row) for row in self.stock]

    def import_inventory(self, external_product_id, lines):
        self.writes.append((external_product_id, list(lines)))
        for line in lines[:1] if self.result_mode == "partial" else lines:
            self.add_stock(line)
        if self.result_mode == "lost":
            raise SalesError("shop_timeout", "店铺请求超时", 504)
        return {"duplicate_only": self.result_mode == "duplicate"}

    def add_stock(self, line, *, sold=False):
        self.stock.append({
            "external_inventory_id": str(len(self.stock) + 201), "content": line,
            "status": "sold" if sold else "available",
        })

    def orders(self):
        return [dict(row) for row in self.sales]


def order(*cards, status="paid", goods_key="fixture-goods"):
    return {
        "order_ref": "fixture-order", "goods_key": goods_key, "status": status,
        "quantity": len(cards) or 1, "sendout": len(cards), "cards": list(cards),
        "amount": "20.00", "fee": "0.12", "fee_payer": "buyer",
        "paid_at": "2026-11-27T08:00:00+00:00",
    }


from tests.sales.sales_service_listing_cases import SalesServiceListingCases
from tests.sales.sales_service_listing_recovery_cases import SalesServiceListingRecoveryCases
from tests.sales.sales_service_orders_cases import SalesServiceOrdersCases

class SalesServiceTests(SalesServiceListingCases, SalesServiceListingRecoveryCases, SalesServiceOrdersCases, PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        store.reset_ready()
        store.init()
        store.save_source({"id": "oracle", "name": "远端", "kind": "remote",
                           "base_url": "https://oracle.example.test", "auth_env": "TEST_ORACLE_AUTH"})
        self.shop = store.save_shop({"name": "测试店铺", "enabled": True,
                                     "external_shop_id": "fixture-merchant"})
        self.product = store.replace_products(self.shop["id"], [PRODUCT])[0]
        self.remote = FakeSource(make_account(17, "remote@example.test"))
        self.local = FakeSource(make_account(17, "local@example.test"))
        self.merchant = FakeShop()
        self._patch(service, "shop_adapter", lambda _shop: self.merchant)
        self._patch(service, "account_source", lambda source: {"local": self.local, "oracle": self.remote}[source["id"]])
        self._patch(service, "executor_id", lambda: "local")
        patcher = patch.dict("os.environ", {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii")})
        patcher.start()
        self.addCleanup(patcher.stop)

    def _patch(self, obj, name, value):
        patcher = patch.object(obj, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _add(self, source, *account_ids):
        return [row["id"] for row in service.add_accounts(source, list(account_ids))["items"]]

    def _submit(self, *ids, request_key=None):
        return service.submit_listing(self.shop["id"], self.product["id"], list(ids), request_key or str(uuid4()))

    def _execute(self, *ids):
        return service.execute_listing(self.shop["id"], self.product["id"], list(ids))

    def _prune_task_history(self, task_id):
        future = integration_private_facts.operations_common_now() + timedelta(days=8)
        with patch.object(common, "_now", return_value=future):
            cleanup = operations.cleanup_terminal_history(retention_days=7, archive=lambda _snapshot: None)
        self.assertEqual(1, cleanup["deleted_tasks"])
        self.assertIsNone(operations.get_task(task_id, include_events=False))
