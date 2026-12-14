"""SalesServiceTests：listing_recovery 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import patch
from core.operations import task_gateway
from core.sales import runtime, service, store
from core.storage.operations import store as operations
from tests.storage_support import integration_private_facts
from tests.sales.test_sales_service import make_account, order


class SalesServiceListingRecoveryCases:
    def test_history_attaches_manual_sale_without_creating_archive_obligation(self):
        remote, = self._add("oracle", 17)
        marked = service.change_status({"item_ids": [remote], "status": "sold"})
        self.assertEqual("sold", marked["items"][0]["status"])
        self.assertFalse(store.get_item(remote)["archive_pending"])
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])

        result = service.execute_sync(self.shop["id"])

        self.assertEqual(1, result["sold_count"])
        self.assertEqual(1, store.list_items()["total"])
        item = store.get_item(remote)
        self.assertEqual("sold", item["status"])
        self.assertEqual("201", item["external_inventory_id"])
        self.assertEqual(self.product["id"], item["product_id"])
        self.assertFalse(item["archive_pending"])
        self.assertEqual([], self.merchant.writes)


    def test_order_requires_the_product_key_and_delivered_material_and_retains_sale_after_refund(self):
        line = self.remote.rows[17]["delivery_line"]
        self.merchant.add_stock(line)
        for invalid in (order(), order(line, goods_key="wrong-goods")):
            self.merchant.sales[:] = [invalid]
            service.execute_sync(self.shop["id"])
            self.assertEqual("listed", store.list_items()["items"][0]["status"])

        self.merchant.sales[:] = [order(line)]
        service.execute_sync(self.shop["id"])
        sold = store.list_items()["items"][0]
        self.assertEqual("sold", sold["status"])
        self.assertEqual("fixture-order", sold["order_ref"])
        self.assertIsNotNone(sold["paid_at"])
        self.assertFalse(sold["archive_pending"])

        self.merchant.sales[:] = [order(status="refunded")]
        service.execute_sync(self.shop["id"])
        refunded = store.get_item(sold["id"])
        self.assertEqual("sold", refunded["status"])
        self.assertEqual("refunded", refunded["order_status"])


    def test_record_order_backfills_missing_amount_and_paid_at_without_overwriting_facts(self):
        remote, = self._add("oracle", 17)
        store.freeze_listing(
            remote, shop_id=self.shop["id"], product_id=self.product["id"],
            fingerprint="order-backfill-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            remote, shop_id=self.shop["id"], product_id=self.product["id"],
            external_inventory_id="order-backfill-inventory",
        )
        item = store.get_item(remote)
        first_order = order(self.remote.rows[17]["delivery_line"])
        service._record_order(item, self.shop, first_order, conn=None)
        saved = store.get_item(remote)
        self.assertEqual(20.0, saved["order_amount"])
        self.assertIsNotNone(saved["paid_at"])

        second_order = dict(first_order, amount="99.00", paid_at="2026-11-30T10:00:00+00:00", status="refunded")
        service._record_order(saved, self.shop, second_order, conn=None)
        unchanged = store.get_item(remote)
        self.assertEqual(20.0, unchanged["order_amount"])
        self.assertEqual(saved["paid_at"], unchanged["paid_at"])
        self.assertEqual("refunded", unchanged["order_status"])


    def test_only_delivered_order_without_inventory_prevents_duplicate_import(self):
        remote, = self._add("oracle", 17)
        self._submit(remote)
        self.merchant.sales[:] = [order(self.remote.rows[17]["delivery_line"])]

        self.assertEqual(1, self._execute(remote)["sold_count"])
        self.assertEqual([], self.merchant.writes)
        self.assertEqual("fixture-order", store.get_item(remote)["order_ref"])


    def test_sync_counts_one_order_for_multiple_delivered_accounts_and_duplicate_rows(self):
        self.remote.rows[18] = make_account(18, "second@example.test")
        receipt = order(self.remote.rows[17]["delivery_line"], self.remote.rows[18]["delivery_line"])
        self.merchant.sales[:] = [receipt, dict(receipt)]

        result = service.execute_sync(self.shop["id"])

        self.assertEqual(1, result["order_count"])
        self.assertEqual(2, result["sold_count"])
        self.assertEqual({"fixture-order"}, {row["order_ref"] for row in store.list_items()["items"]})


    def test_legacy_archive_pending_is_cancelled_without_reading_or_mutating_source(self):
        remote, = self._add("oracle", 17)
        store.patch_item(remote, {"archived": True, "archive_pending": True,
                                  "archive_owner_id": "local"}, event="legacy_pending")
        with patch.object(service, "account_source", side_effect=AssertionError("取消旧待办不读取来源")):
            result = service.process_archives(item_ids=[remote])

        self.assertEqual(0, result["archived_count"])
        self.assertEqual(1, result["cancelled_count"])
        self.assertFalse(store.get_item(remote)["archive_pending"])
        self.assertTrue(store.get_item(remote)["archived"])
        self.assertEqual([], self.remote.archive_calls)
        self.assertEqual("archive_cancelled", store.list_events(remote)[-1]["event"])


    def test_legacy_pending_scan_cancels_archived_and_active_snapshots_without_changing_facts(self):
        self.remote.rows[18] = make_account(18, "previously-archived@example.test", archived=True)
        first, second = self._add("oracle", 17, 18)
        for item_id, archived in ((first, False), (second, True)):
            store.patch_item(item_id, {"archived": archived, "archive_pending": True,
                                      "archive_owner_id": "local"}, event="legacy_pending")
        with patch.object(service, "account_source", side_effect=AssertionError("取消旧待办不读取来源")):
            result = service.process_archives()
            repeated = service.process_archives()

        self.assertEqual(2, result["cancelled_count"])
        self.assertEqual(0, repeated["cancelled_count"])
        self.assertFalse(store.get_item(first)["archived"])
        self.assertTrue(store.get_item(second)["archived"])
        for item_id in (first, second):
            saved = store.get_item(item_id, private=True)
            self.assertFalse(saved["archive_pending"])
            self.assertEqual("", saved["archive_owner_id"])
            self.assertEqual(1, sum(event["event"] == "archive_cancelled" for event in store.list_events(item_id)))


    def test_terminal_listing_with_pending_material_is_enqueued_again_only_once(self):
        remote, = self._add("oracle", 17)
        receipt = self._submit(remote)
        self.assertEqual(0, runtime.enqueue_recoveries())
        integration_private_facts.operations_store_request_run_cancel(receipt["run_id"], reason="模拟进程中断")

        self.assertEqual(1, runtime.enqueue_recoveries())
        self.assertEqual(0, runtime.enqueue_recoveries())
        restored, original = service.list_jobs()
        self.assertNotEqual(original["run_id"], restored["run_id"])
        self.assertEqual("queued", restored["status"])
        self.assertEqual(original["product_id"], restored["product_id"])


    def test_listing_recovery_after_task_retention_keeps_the_frozen_product_key(self):
        self.remote.rows[18] = make_account(18, "second@example.test")
        first, second = self._add("oracle", 17, 18)
        accepted = self._submit(first, second)
        integration_private_facts.operations_store_request_run_cancel(accepted["run_id"], reason="模拟进程中断")
        self._prune_task_history(accepted["task_id"])
        self.assertEqual(1, runtime.enqueue_recoveries())
        self.assertEqual(1, self._execute(first)["listed_count"])

        self.merchant.product["goods_key"] = "changed-product-key"
        service.check_shop(self.shop["id"])
        result = self._execute(second)

        self.assertEqual("listing_target_changed", result["items"][0]["error_code"])
        self.assertEqual("pending", store.get_item(second)["sync_status"])
        self.assertEqual(1, len(self.merchant.writes))


    def test_user_cancel_pauses_recovery_and_manual_retry_reopens_original_intent(self):
        runtime.register_actions()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        accepted = self._submit(remote)
        task = operations.get_task(accepted["task_id"], include_events=False)
        cancel = task_gateway.operation_action("sales_sync", "cancel", source_system="native_operations")
        retry = task_gateway.operation_action("sales_sync", "retry", source_system="native_operations")

        self.assertTrue(cancel(task)["ok"])
        self.assertEqual("paused", store.get_item(remote)["sync_status"])
        self.assertEqual(0, runtime.enqueue_recoveries())
        self.assertEqual([], self.merchant.writes)
        status = service.change_status({"item_ids": [remote], "status": "for_sale"})
        self.assertEqual("listing_intent_active", status["items"][0]["error_code"])
        cancelled = operations.get_task(accepted["task_id"], include_events=False)
        retried = retry(cancelled)
        self.assertTrue(retried["accepted"])
        self.assertNotEqual(accepted["run_id"], retried["run_id"])
        self.assertEqual("pending", store.get_item(remote)["sync_status"])
        self.assertEqual(1, self._execute(remote)["listed_count"])


    def test_sync_confirms_stock_from_a_paused_listing_even_after_task_retention(self):
        runtime.register_actions()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        accepted = self._submit(remote)
        task = operations.get_task(accepted["task_id"], include_events=False)
        cancel = task_gateway.operation_action("sales_sync", "cancel", source_system="native_operations")
        self.assertTrue(cancel(task)["ok"])
        self._prune_task_history(accepted["task_id"])
        self.merchant.add_stock(self.remote.rows[17]["delivery_line"])

        self.assertEqual(1, service.execute_sync(self.shop["id"])["listed_count"])
        item = store.get_item(remote)
        self.assertEqual("listed", item["status"])
        self.assertFalse(item["archive_pending"])
        self.assertEqual([], self.merchant.writes)
        self.assertEqual([], self.remote.archive_calls)
        self.assertEqual(0, runtime.enqueue_recoveries())
