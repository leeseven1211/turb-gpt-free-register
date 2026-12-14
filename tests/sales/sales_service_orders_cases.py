"""SalesServiceTests：orders 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
from unittest.mock import patch
from urllib.error import HTTPError
from core.operations import task_gateway
from core.sales import runtime, service, store
from core.sales.errors import SalesError
from core.storage.operations import store as operations
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import integration_private_facts
from tests.sales.test_sales_service import make_account


class SalesServiceOrdersCases:
    def test_archived_shop_legacy_archive_recovery_is_queued_and_cancelled(self):
        fixture = install_native_settlement_fixture(self)
        self.addCleanup(fixture.close)
        runtime.register_handler()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        store.freeze_listing(
            remote, shop_id=self.shop["id"], product_id=self.product["id"],
            fingerprint="archived-recovery-material", delivery_ciphertext="ciphertext",
        )
        store.confirm_inventory(
            remote, shop_id=self.shop["id"], product_id=self.product["id"],
            external_inventory_id="archived-recovery-inventory",
        )
        store.patch_item(remote, {"archive_pending": True}, event="legacy_pending")
        self.assertTrue(store.get_item(remote)["archive_pending"])

        service.delete_shop(self.shop["id"])
        self.assertEqual(1, runtime.enqueue_recoveries())
        job, = service.list_jobs()
        self.assertEqual("queued", job["status"])
        task_gateway._execute_operation_handler("sales_sync", job["run_id"])
        fixture.wait_for_run_released(job["run_id"])

        self.assertEqual([], self.remote.archive_calls)
        self.assertFalse(store.get_item(remote)["archived"])
        self.assertFalse(store.get_item(remote)["archive_pending"])
        self.assertEqual("archive_cancelled", store.list_events(remote)[-1]["event"])
        self.assertEqual("success", service.list_jobs()[0]["status"])


    def test_shared_worker_runs_listing_and_persists_public_result(self):
        fixture = install_native_settlement_fixture(self)
        self.addCleanup(fixture.close)
        runtime.register_handler()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        accepted = self._submit(remote)

        task_gateway._execute_operation_handler("sales_sync", accepted["run_id"])
        fixture.wait_for_run_released(accepted["run_id"])

        job, = service.list_jobs()
        self.assertEqual("success", job["status"])
        self.assertEqual("listed", job["result_summary"]["items"][0]["status"])
        self.assertEqual(0, job["result_summary"]["archived_count"])
        self.assertFalse(store.get_item(remote)["archived"])
        self.assertEqual([], self.remote.archive_calls)

        self.remote.rows[18] = make_account(18, "second@example.test")
        second, = self._add("oracle", 18)
        self.remote.archive_failure = True
        accepted = self._submit(second)
        task_gateway._execute_operation_handler("sales_sync", accepted["run_id"])
        fixture.wait_for_run_released(accepted["run_id"])

        job = next(row for row in service.list_jobs() if row["run_id"] == accepted["run_id"])
        self.assertEqual("success", job["status"])
        self.assertEqual("listed", job["result_summary"]["items"][0]["status"])
        self.assertNotIn("archive_error_code", job["result_summary"]["items"][0])
        self.assertFalse(store.get_item(second)["archive_pending"])
        self.assertEqual([], self.remote.archive_calls)


    def test_worker_persists_listing_write_and_readback_causes_without_changing_result(self):
        fixture = install_native_settlement_fixture(self)
        self.addCleanup(fixture.close)
        runtime.register_handler()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        accepted = self._submit(remote)
        trace = []

        def write(_product, _lines):
            trace.append("写入")
            raise SalesError("shop_auth_invalid", "合成平台业务拒绝", 401)

        def inventory(_product):
            trace.append("回读")
            if len(trace) == 1:
                return []
            raise SalesError("shop_http_error", "合成店铺回读失败", 502) from HTTPError(
                "https://example.test/stock", 502, "synthetic", {}, None,
            )

        with patch.object(self.merchant, "import_inventory", side_effect=write), patch.object(self.merchant, "inventory", side_effect=inventory):
            task_gateway._execute_operation_handler("sales_sync", accepted["run_id"])
            fixture.wait_for_run_released(accepted["run_id"])

        self.assertEqual(["回读", "写入", "回读"], trace)
        self.assertEqual([], self.remote.archive_calls)
        run = integration_private_facts.operations_store_get_run(accepted["run_id"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("shop_http_error", run["result_summary"]["error_code"])
        diagnostic = run["diagnostic"]
        projected = operations.get_task(accepted["task_id"], include_events=False)
        self.assertEqual("ready", projected["diagnostic_state"])
        self.assertEqual(diagnostic, projected["runs"][0]["diagnostic"])
        self.assertEqual("sales_inventory_readback", diagnostic["primary"]["location"]["operation"])
        self.assertEqual(502, diagnostic["primary"]["evidence"]["http_status"])
        issue, = diagnostic["issues"]
        self.assertEqual("shop_auth_invalid", issue["reason_code"])
        self.assertEqual("sales_inventory_import", issue["location"]["operation"])
        self.assertNotIn("http_status", issue["evidence"])


    def test_worker_keeps_listing_failure_without_archive_cleanup(self):
        fixture = install_native_settlement_fixture(self)
        self.addCleanup(fixture.close)
        runtime.register_handler()
        self.addCleanup(task_gateway.unregister_operation_handler, "sales_sync")
        remote, = self._add("oracle", 17)
        local, = self._add("local", 17)
        self.remote.archive_failure = True
        self.merchant.result_mode = "partial"
        accepted = self._submit(remote, local)

        task_gateway._execute_operation_handler("sales_sync", accepted["run_id"])
        fixture.wait_for_run_released(accepted["run_id"])

        run = integration_private_facts.operations_store_get_run(accepted["run_id"])
        self.assertEqual("partial_success", run["status"])
        self.assertEqual(0, run["result_summary"]["archive_failed_count"])
        self.assertEqual(1, run["result_summary"]["failed_count"])
        diagnostic = run["diagnostic"]
        self.assertEqual("listing_inventory_unconfirmed", diagnostic["primary"]["reason_code"])
        self.assertEqual([], [cause for cause in diagnostic["related_causes"] if cause["relation"] == "cleanup"])
        self.assertEqual([], self.remote.archive_calls)
        self.assertEqual([], self.local.archive_calls)


    def test_periodic_sync_skips_a_shop_that_changed_owner_after_scan(self):
        scanned = store.list_shops()
        service.save_shop({"id": self.shop["id"], "owner_id": "oracle"})

        with patch.object(store, "list_shops", return_value=scanned):
            runtime._enqueue_periodic_syncs({})

        self.assertEqual([], service.list_jobs())


    def test_merchant_change_after_submission_keeps_listing_intent_pending(self):
        remote, = self._add("oracle", 17)
        self._submit(remote)
        self.merchant.merchant = "other-merchant"
        with self.assertRaises(SalesError) as mismatch:
            self._execute(remote)

        self.assertEqual("shop_identity_mismatch", mismatch.exception.code)
        self.assertEqual([], self.merchant.writes)
        self.assertEqual("pending", store.get_item(remote)["sync_status"])


    def test_other_executor_cannot_submit_or_execute_shop_operations(self):
        self._patch(service, "executor_id", lambda: "oracle")
        remote, = self._add("oracle", 17)
        for action in (lambda: self._submit(remote),
                       lambda: service.submit_sync(self.shop["id"]),
                       lambda: service.execute_sync(self.shop["id"]),
                       lambda: self._execute(remote)):
            with self.assertRaises(SalesError) as forbidden:
                action()
            self.assertEqual("shop_executor_mismatch", forbidden.exception.code)
        self.assertEqual([], self.merchant.writes)
