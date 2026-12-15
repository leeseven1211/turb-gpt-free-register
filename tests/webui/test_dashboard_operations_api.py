# -*- coding: utf-8 -*-
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


class DashboardOperationsApiTests(DashboardApiFixture, PostgresTestCase):
    @patch("webui.runtime.account_task_store.start_dispatcher")
    @patch("webui.runtime.account_task_store.submit_durable_operation", return_value={
        "accepted": True,
        "busy": False,
        "reused": False,
        "task_id": 901,
        "run_id": 902,
        "status": "queued",
        "source_system": "webui_runtime",
        "source_id": "account-setup:1:test",
    })
    @patch("core.storage.db_legacy.get_account", return_value={
        "id": 1,
        "email": "setup@example.com",
        "account_status": "active",
    })
    def test_account_setup_endpoint_queues_configuration_without_codex(self, _get_account, submit, start_dispatcher):
        response = self.client.post("/api/accounts/1/setup", headers=self.headers, json={})
        self.assertEqual(response.status_code, 202)
        payload = response.get_json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["task_id"], 901)
        self.assertEqual(submit.call_args.kwargs["task_type"], "account_setup_retry")
        self.assertEqual(submit.call_args.kwargs["trigger"], "manual_account_setup")
        self.assertEqual(submit.call_args.kwargs["source_system"], "webui_runtime")
        self.assertEqual(submit.call_args.kwargs["data"]["steps"], ["password", "plan_check", "twofa"])
        start_dispatcher.assert_not_called()

    def test_operation_poll_can_omit_navigation_and_keeps_compact_batches(self):
        import json
        from core import operation_task_store
        batches = [{"id": index, "batch_uuid": str(index), "title": "批次", "status": "success",
                    "data": {"request": "x" * 5000}} for index in range(50)]
        with patch.object(operation_task_store, "list_tasks", return_value={"ok": True, "items": [{"id": index, "result_summary": {"message": "x" * 1200}} for index in range(20)], "total": 20}) as listing, \
             patch.object(operation_task_store, "list_batches", return_value=batches) as batch_listing:
            response = self.client.get("/api/operations?page_size=20", headers=self.headers)
            payload = response.get_json()
            self.assertLess(len(json.dumps(payload)), 50000)
            self.assertLess(len(json.dumps(payload["batches"])), 10000)
            self.assertEqual(payload["batches"][0]["title"], "批次")
            self.assertNotIn("data", payload["batches"][0])
            self.assertTrue(payload["revision"])
            batch_listing.reset_mock()
            response = self.client.get("/api/operations?include_batches=0&include_facets=0", headers=self.headers)
            self.assertNotIn("batches", response.get_json())
            batch_listing.assert_not_called()
            self.assertFalse(listing.call_args.kwargs["include_facets"])
