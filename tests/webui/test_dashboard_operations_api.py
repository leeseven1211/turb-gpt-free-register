# -*- coding: utf-8 -*-
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


from tests.storage_support import ancillary_record_facts

class DashboardOperationsApiTests(DashboardApiFixture, PostgresTestCase):
    def test_jobs_status_filter_keeps_global_counts(self):
        ancillary_record_facts.seed_jobs([
            {"job_uuid": "j3", "status": "success"},
            {"job_uuid": "j2", "status": "failed"},
            {"job_uuid": "j1", "status": "failed"},
        ])
        response = self.client.get(
            "/api/jobs?paged=1&page=1&page_size=20&status=failed",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["total"], 2)
        self.assertTrue(all(item["status"] == "failed" for item in payload["items"]))
        self.assertEqual(payload["status_counts"], {"success": 1, "failed": 2, "active": 0})
        self.assertEqual({item["value"] for item in payload["facets"]["status"]}, {"success", "failed"})

    def test_jobs_query_and_email_source_filters(self):
        ancillary_record_facts.seed_jobs([
            {"job_uuid": "j3", "status": "failed", "email": "target@example.com", "email_source": "email_butler"},
            {"job_uuid": "j2", "status": "success", "email": "other@example.com", "email_source": "email_butler"},
            {"job_uuid": "j1", "status": "failed", "email": "target@elsewhere.com", "email_source": "outlook"},
        ])
        response = self.client.get(
            "/api/jobs?paged=1&page=1&page_size=20&q=target&email_source=email_butler",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["email"], "target@example.com")
        self.assertEqual(payload["status_counts"], {"failed": 1, "active": 0})

    def test_jobs_date_range_filter(self):
        ancillary_record_facts.seed_jobs([
            {"job_uuid": "j3", "status": "success", "created_at": "2026-08-11T10:00:00"},
            {"job_uuid": "j2", "status": "failed", "created_at": "2026-08-10T10:00:00"},
        ])
        response = self.client.get(
            "/api/jobs?paged=1&page=1&page_size=20&date_from=2026-08-11&date_to=2026-08-11",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["status"], "success")

    def test_jobs_column_filters_can_be_combined(self):
        ancillary_record_facts.seed_jobs([
            {"id": 31, "job_uuid": "j31", "status": "failed", "email": "target@example.com", "proxy_provider": "1024proxy", "proxy_region": "JP", "error_message": "OTP timeout"},
            {"id": 32, "job_uuid": "j32", "status": "failed", "email": "other@example.com", "proxy_provider": "1024proxy", "proxy_region": "US", "error_message": "browser timeout"},
        ])
        response = self.client.get(
            "/api/jobs?paged=1&page=1&page_size=20&id=31&email=target&proxy=jp&error=otp",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["id"], 31)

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
    @patch("webui.app.db.get_account", return_value={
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
