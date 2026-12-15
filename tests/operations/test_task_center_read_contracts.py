"""任务响应副本、公开详情与真实只读查询契约。"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core import operation_task_store
from core.operations import query_service, run_log
from core.storage.operations import legacy_task_store
from tests.operations.test_task_center_queries import assert_contract, client
from tests.support_pg import PostgresTestCase


class TaskCenterOwnershipRegressionTests(unittest.TestCase):
    def setUp(self):
        self.client = client()

    def test_list_capabilities_use_internal_status_and_leave_repository_row_intact(self):
        row = {
            "id": 41, "status": "failed", "internal_status": "attention_required",
            "target_status": "failed", "internal_target_status": "request_unknown",
            "result_summary": {"evidence": ["original"]},
        }
        original = deepcopy(row)

        def annotate(rows):
            self.assertEqual(("attention_required", "request_unknown"),
                             (rows[0]["status"], rows[0]["target_status"]))
            rows[0]["result_summary"]["evidence"].append("capability")
            rows[0]["next_actions"] = [{"action": "test_capability"}]

        with (
            patch.object(query_service.operation_task_store, "list_tasks", return_value={
                "items": [row], "total": 1, "facets": {"status": []},
            }) as listing,
            patch.object(query_service.operation_task_store, "list_batches", return_value=[
                {"id": 3, "status": "attention_required", "data": {"internal": "omitted"}},
            ]) as batches,
            patch.object(query_service.svc, "attach_registration_resume_retry_info", side_effect=annotate),
        ):
            result = self.client.get("/api/operations?type=custom&q=%20test%20&batch_id=3").get_json()
            limited = self.client.get(
                "/api/operations?type=custom&q=test&batch_id=3&include_facets=false&include_batches=0"
            ).get_json()
        self.assertEqual(original, row)
        self.assertEqual("failed", result["items"][0]["status"])
        self.assertEqual([{"action": "test_capability"}], result["items"][0]["next_actions"])
        self.assertEqual(["original", "capability"], result["items"][0]["result_summary"]["evidence"])
        self.assertEqual([{"id": 3, "status": "failed"}], result["batches"])
        self.assertEqual(result["revision"], limited["revision"])
        self.assertNotIn("batches", limited)
        self.assertNotIn("facets", limited)
        self.assertEqual(("custom", "test", 3), tuple(listing.call_args.kwargs[key] for key in ("task_type", "q", "batch_id")))
        batches.assert_called_once_with(limit=50)

    def test_detail_keeps_native_debug_links_and_does_not_modify_repository_evidence(self):
        row = {
            "id": 41, "source_system": "native_operations", "task_type": "test", "status": "success",
            "runs": [{"id": 51, "status": "request_unknown"}],
            "parent": {"id": 40, "status": "request_unknown"}, "result_summary": {"evidence": []},
        }
        original = deepcopy(row)
        with (
            patch.object(query_service.operation_task_store, "get_task", return_value=row) as read,
            patch.object(query_service.svc, "attach_registration_resume_retry_info",
                         side_effect=lambda rows: rows[0]["result_summary"]["evidence"].append("read")),
            patch("core.operations.debug.describe", return_value={
                "available": True, "page_state_available": False, "screenshot_available": True,
            }),
        ):
            result = self.client.get("/api/operations/41?include_events=off").get_json()["task"]
        self.assertEqual(original, row)
        read.assert_called_once_with(41, include_events=False, for_display=True)
        self.assertEqual("failed", result["parent"]["status"])
        run = result["runs"][0]
        self.assertEqual("failed", run["status"])
        self.assertEqual("/api/operations/41/runs/51/debug/har", run["debug_artifacts"]["har_url"])
        self.assertEqual("", run["debug_artifacts"]["page_state_url"])
        self.assertEqual("/api/operations/41/runs/51/debug/screenshot", run["debug_artifacts"]["screenshot_url"])

    def test_events_distinguish_omitted_cursor_and_zero_and_progress_preserves_evidence(self):
        progress = {"outcome": {"status": "request_unknown"}, "remote_receipt": {"status": "request_unknown"}}
        with (
            patch.object(query_service.operation_task_store, "list_task_events",
                         side_effect=lambda task_id, *, run_id, after_id, limit: {"next_after_id": after_id, "limit": limit}),
            patch.object(query_service.operation_task_store, "get_run_progress",
                         side_effect=[progress, LookupError("执行实例不存在")]),
        ):
            base = "/api/operations/41/runs/51"
            self.assertEqual({"ok": True, "next_after_id": None, "limit": 200},
                             self.client.get(f"{base}/events").get_json())
            self.assertEqual({"ok": True, "next_after_id": 0, "limit": 8},
                             self.client.get(f"{base}/events?after_id=0&limit=8").get_json())
            result = self.client.get(f"{base}/progress").get_json()["progress"]
            missing = self.client.get(f"{base}/progress")
        self.assertEqual("failed", result["outcome"]["status"])
        self.assertEqual("request_unknown", result["remote_receipt"]["status"])
        self.assertEqual("request_unknown", progress["outcome"]["status"])
        self.assertEqual(404, missing.status_code)
        self.assertEqual({"ok": False, "error": "执行实例不存在"}, missing.get_json())


class TaskCenterQueryStoreTests(PostgresTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        root = Path(self.directory.name)
        self.patches = [patch.object(run_log, "_LOG_ROOT", root), patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"),
                        patch.object(legacy_task_store, "_SCHEMA", self.schema)]
        for item in self.patches:
            item.start()
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        self.http = client()

    def tearDown(self):
        run_log.clear_current_context()
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()

    def create(self, account_id):
        return operation_task_store.create_runtime_task(task_type="token_refresh", account_id=account_id,
                                                       email=f"sample-{account_id}@example.test", trigger="test")

    def test_cross_task_run_has_no_events_and_cannot_read_progress_or_logs(self):
        first, second = self.create(1), self.create(2)
        operation_task_store.append_runtime_event(second["run"]["id"], stage="network", state="success", message="其他任务事件")
        base = f"/api/operations/{first['id']}/runs/{second['run']['id']}"
        for suffix in ("progress", "logs"):
            self.assertEqual(404, self.http.get(f"{base}/{suffix}").status_code)
        events = self.http.get(f"{base}/events").get_json()
        self.assertEqual([], events["items"])

    def test_event_and_log_pages_keep_order_without_duplicate_records(self):
        task = self.create(3)
        task_id, run_id = task["id"], task["run"]["id"]
        for state in ("running", "success", "running", "failed"):
            operation_task_store.append_runtime_event(run_id, stage="network", state=state, message=f"测试阶段 {state}")
        base = f"/api/operations/{task_id}/runs/{run_id}"
        first = self.http.get(f"{base}/events?after_id=0&limit=2").get_json()
        second = self.http.get(f"{base}/events?after_id={first['next_after_id']}&limit=2").get_json()
        ids = [row["id"] for row in first["items"] + second["items"]]
        self.assertEqual(sorted(set(ids)), ids)
        self.assertTrue(first["has_more"])
        first_log = self.http.get(f"{base}/logs?cursor=0&limit=2").get_json()
        second_log = self.http.get(f"{base}/logs?cursor={first_log['next_cursor']}&limit=2").get_json()
        self.assertGreater(second_log["next_cursor"], first_log["next_cursor"])
        first_events = {row.get("event_uuid") for row in first_log["items"]}
        self.assertTrue(first_events.isdisjoint({row.get("event_uuid") for row in second_log["items"]}))

    def test_real_payloads_match_contract_types_and_required_fields(self):
        task = self.create(4)
        schema = json.loads((Path(__file__).resolve().parents[2] / "contracts/task-center.openapi.json").read_text())["components"]["schemas"]
        base = f"/api/operations/{task['id']}/runs/{task['run']['id']}"
        cases = [('/api/operations?include_facets=0&include_batches=0', 'OperationList'),
                 (f"/api/operations/{task['id']}?include_events=0", 'OperationDetail'),
                 (f"{base}/progress", 'ProgressResponse'), (f"{base}/events", 'EventsResponse'), (f"{base}/logs", 'LogsResponse')]
        for url, name in cases:
            with self.subTest(name=name):
                response = self.http.get(url)
                self.assertEqual(200, response.status_code)
                assert_contract(response.get_json(), schema[name], schema)
