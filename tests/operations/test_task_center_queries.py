"""任务中心应用查询和 HTTP 契约回归；不运行任何业务 worker。"""
from __future__ import annotations

from copy import deepcopy
import json
import logging
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from flask import Flask

from core import operation_task_store
from core.operations import query_service
from core.operations.contracts import OperationQuery
from webui.routes import operations
from webui.runtime import WebUIContext


def client():
    app = Flask(__name__)
    app.register_blueprint(operations.create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
    return app.test_client()


def assert_contract(value, spec, schemas, path="响应"):
    """验证本契约使用的结构与类型；领域扩展属性保持开放。"""
    if "$ref" in spec:
        return assert_contract(value, schemas[spec["$ref"].rsplit("/", 1)[-1]], schemas, path)
    if "anyOf" in spec:
        for branch in spec["anyOf"]:
            try:
                assert_contract(value, branch, schemas, path)
                return
            except AssertionError:
                continue
        raise AssertionError(f"{path} 不符合任何允许类型：{type(value).__name__}")
    if "const" in spec:
        assert value == spec["const"], f"{path} 常量不匹配"
    types = spec.get("type", [])
    types = [types] if isinstance(types, str) else types
    matches = {"null": value is None, "string": isinstance(value, str),
               "integer": isinstance(value, int) and not isinstance(value, bool),
               "number": isinstance(value, (int, float)) and not isinstance(value, bool),
               "boolean": isinstance(value, bool), "array": isinstance(value, list), "object": isinstance(value, dict)}
    assert not types or any(matches.get(name, False) for name in types), f"{path} 应为 {types}，实际 {type(value).__name__}"
    if isinstance(value, dict):
        for key in spec.get("required", []):
            assert key in value, f"{path} 缺少 {key}"
        properties = spec.get("properties", {})
        for key, item in value.items():
            child = properties.get(key, spec.get("additionalProperties"))
            if isinstance(child, dict):
                assert_contract(item, child, schemas, f"{path}.{key}")
    if isinstance(value, list) and "items" in spec:
        for index, item in enumerate(value):
            assert_contract(item, spec["items"], schemas, f"{path}[{index}]")


class TaskCenterQueryTests(unittest.TestCase):
    def test_bulk_context_identifiers_match_public_contract(self):
        from core.bulk_operations import execution

        rows = [{"id": 41, "last_run_id": 51, "task_type": "token_refresh", "status": "success"}]
        work = Mock(spec=["managed_links"])
        work.managed_links.return_value = {
            51: {"run_id": 51, "batch_id": 3, "round_id": 9, "canonical_target_id": "account:7"},
        }
        with patch.object(execution.bulk_execution, "schema_initialized", return_value=True), \
                patch.object(execution, "bulk_fact_work", return_value=work):
            execution.attach_context(work, rows)
        work.managed_links.assert_called_once_with({51}, initialized=True)
        with patch.object(operation_task_store, "list_tasks", return_value={"ok": True, "items": rows, "total": 1, "page": 1, "page_size": 20}):
            response = client().get("/api/operations?include_facets=0&include_batches=0").get_json()
        self.assertEqual("3", response["items"][0]["bulk_batch_id"])
        self.assertEqual("9", response["items"][0]["bulk_round_id"])
        schemas = json.loads((Path(__file__).resolve().parents[2] / "contracts/task-center.openapi.json").read_text())["components"]["schemas"]
        assert_contract(response, schemas["OperationList"], schemas)

    def test_http_filters_keep_existing_names_defaults_and_values(self):
        args = {
            "page": "2", "page_size": "20", "type": "token_refresh", "status": "failed,success",
            "source": "native_operations", "q": " 查询 ", "batch_id": "4", "task_id": "41",
            "target": "example.test", "target_status": "account_available", "batch": "测试批次",
            "run_count": "4+", "stage": "email_otp", "created_from": "2026-11-01",
            "created_to": "2026-11-13", "result": "超时", "include_facets": "0", "include_batches": "no",
        }
        with patch.object(operation_task_store, "list_tasks", return_value={"ok": True, "items": [], "total": 0}) as listing, \
                patch.object(operation_task_store, "list_batches") as batches:
            response = client().get("/api/operations", query_string=args)
        self.assertEqual(200, response.status_code)
        expected = OperationQuery(page=2, page_size=20, task_type="token_refresh", status="failed,success",
                                  source="native_operations", q="查询", batch_id=4, task_id="41", target="example.test",
                                  target_status="account_available", batch="测试批次", run_count="4+", stage="email_otp",
                                  created_from="2026-11-01", created_to="2026-11-13", result="超时", include_facets=False,
                                  include_batches=False)
        listing.assert_called_once_with(**expected.store_arguments(), public_status=True)
        batches.assert_not_called()
        self.assertNotIn("facets", response.get_json())
        self.assertNotIn("batches", response.get_json())

    def test_registration_capability_uses_internal_state_without_mutating_source(self):
        row = {"id": 41, "task_type": "registration", "status": "failed", "internal_status": "attention_required",
               "target_status": "failed", "internal_target_status": "request_unknown", "source_system": "registration_chains",
               "result_summary": {}, "next_actions": []}
        original = deepcopy(row)
        observed = []

        def attach(rows):
            observed.append((rows[0]["status"], rows[0]["target_status"]))
            rows[0]["next_actions"] = [{"action": "registration_retry", "label": "重跑", "source_job_id": 17}]
            rows[0]["retryable"] = True

        with patch.object(operation_task_store, "list_tasks", return_value={"ok": True, "items": [row], "total": 1}), \
                patch.object(query_service.svc, "attach_registration_resume_retry_info", side_effect=attach):
            result = query_service.list_operations(OperationQuery(include_facets=False, include_batches=False))
        self.assertEqual([("attention_required", "request_unknown")], observed)
        self.assertEqual(original, row)
        self.assertEqual("failed", result["items"][0]["status"])
        self.assertEqual("attention_required", result["items"][0]["internal_status"])
        self.assertEqual("registration_retry", result["items"][0]["next_actions"][0]["action"])

    def test_metadata_does_not_change_list_revision_and_batches_are_compact(self):
        listing = {"ok": True, "items": [{"id": 1, "task_type": "live_check", "status": "success"}], "total": 1,
                   "facets": {"status": [{"value": "success", "count": 1}]}}
        with patch.object(operation_task_store, "list_tasks", return_value=listing), \
                patch.object(operation_task_store, "list_batches", return_value=[{
                    "id": 2, "title": "测试", "status": "attention_required", "data": {"request": "large"},
                }]) as batches:
            first = query_service.list_operations(OperationQuery())
            second = query_service.list_operations(OperationQuery(include_facets=False, include_batches=False))
        self.assertEqual(first["revision"], second["revision"])
        self.assertEqual({"id": 2, "title": "测试", "status": "failed"}, first["batches"][0])
        self.assertNotIn("facets", second)
        batches.assert_called_once_with(limit=50)

    def test_detail_omits_events_only_when_requested_and_classifies_historical_run(self):
        record = {"id": 41, "task_type": "token_refresh", "source_system": "account_action_tasks", "status": "success",
                  "runs": [{"id": 51, "status": "attention_required", "progress_stage": "complete",
                            "error_code": "request_unknown", "error_message": "远端结果待确认：查活失败",
                            "result_summary": {"outcome": "request_unknown", "error_category": "email", "auth_method": "email_otp"}}],
                  "parent": {"id": 40, "status": "request_unknown"}}
        original = deepcopy(record)
        with patch.object(operation_task_store, "get_task", return_value=record) as get_task:
            response = client().get("/api/operations/41?include_events=0")
            get_task.assert_called_once_with(41, include_events=False, for_display=True)
            get_task.reset_mock()
            client().get("/api/operations/41")
            get_task.assert_called_once_with(41, include_events=True, for_display=True)
        result = response.get_json()["task"]
        self.assertEqual("failed", result["runs"][0]["status"])
        self.assertEqual("MAIL-RECEIPT", result["runs"][0]["error_info"]["display_code"])
        self.assertEqual("failed", result["parent"]["status"])
        self.assertEqual(original, record)

    def test_detail_response_owns_nested_events_runs_parent_and_capability_edits(self):
        record = {"id": 41, "task_type": "registration", "status": "attention_required",
                  "result_summary": {"evidence": ["original"]},
                  "events": [{"id": 1, "detail": {"trace": ["original"]}}],
                  "runs": [{"id": 51, "status": "attention_required", "data": {"trace": ["original"]}}],
                  "parent": {"id": 40, "status": "request_unknown", "data": {"trace": ["original"]}}}
        original = deepcopy(record)

        def attach(rows):
            rows[0]["result_summary"]["evidence"].append("capability")

        with patch.object(operation_task_store, "get_task", return_value=record), \
                patch.object(query_service.svc, "attach_registration_resume_retry_info", side_effect=attach):
            result = query_service.get_operation(41)
        self.assertEqual("failed", result["status"])
        self.assertEqual("failed", result["runs"][0]["status"])
        self.assertEqual("failed", result["parent"]["status"])
        self.assertEqual(["original", "capability"], result["result_summary"]["evidence"])
        result["events"][0]["detail"]["trace"].append("response")
        result["runs"][0]["data"]["trace"].append("response")
        result["parent"]["data"]["trace"].append("response")
        self.assertEqual(original, record)

    def test_list_items_and_public_record_keep_nested_input_ownership(self):
        row = {"id": 41, "task_type": "token_refresh", "status": "attention_required",
               "data": {"trace": ["original"]}, "result_summary": {"evidence": ["original"]}}
        original = deepcopy(row)

        def attach(rows):
            rows[0]["data"]["trace"].append("capability")

        with patch.object(operation_task_store, "list_tasks", return_value={"items": [row], "total": 1}), \
                patch.object(query_service.svc, "attach_registration_resume_retry_info", side_effect=attach):
            result = query_service.list_operations(OperationQuery(include_facets=False, include_batches=False))
        self.assertEqual("failed", result["items"][0]["status"])
        result["items"][0]["result_summary"]["evidence"].append("response")
        standalone = query_service.public_operation_record(row)
        standalone["data"]["trace"].append("standalone")
        standalone["result_summary"]["evidence"].append("standalone")
        self.assertEqual(original, row)

    def test_missing_detail_and_read_errors_keep_404_shape(self):
        with patch.object(operation_task_store, "get_task", return_value=None):
            result = client().get("/api/operations/41")
        self.assertEqual(404, result.status_code)
        self.assertEqual({"ok": False, "error": "任务不存在"}, result.get_json())
        for route, method in (("progress", "get_run_progress"), ("events", "list_task_events"), ("logs", "read_task_run_log")):
            with self.subTest(route=route), patch.object(operation_task_store, method, side_effect=LookupError("执行实例不存在")):
                result = client().get(f"/api/operations/41/runs/51/{route}")
                self.assertEqual(404, result.status_code)
                self.assertEqual({"ok": False, "error": "执行实例不存在"}, result.get_json())

    def test_progress_projects_status_without_rewriting_receipt_evidence(self):
        progress = {"outcome": {"status": "attention_required"}, "main_steps": [{"state": "request_unknown"}],
                    "remote_receipt": {"status": "request_unknown"}}
        with patch.object(operation_task_store, "get_run_progress", return_value=progress) as read:
            result = client().get("/api/operations/41/runs/51/progress").get_json()["progress"]
        read.assert_called_once_with(41, 51, public_status=True)
        self.assertEqual("failed", result["outcome"]["status"])
        self.assertEqual("request_unknown", result["remote_receipt"]["status"])
        self.assertEqual("attention_required", progress["outcome"]["status"])

    def test_progress_contract_preserves_fractional_event_duration(self):
        from core.operations.progress import build_progress_snapshot

        progress = build_progress_snapshot(41, 51, "token_refresh", {"status": "running"}, [{
            "id": 1, "run_id": 51, "stage": "network", "event_type": "stage.running", "message": "阶段计时",
            "created_at": "2026-11-13T00:00:00Z", "detail": {"step_state": "running", "duration_ms": 12.75},
        }])
        with patch.object(operation_task_store, "get_run_progress", return_value=progress):
            response = client().get("/api/operations/41/runs/51/progress").get_json()
        self.assertIn(12.75, [item.get("duration_ms") for item in response["progress"]["main_steps"]])
        schemas = json.loads((Path(__file__).resolve().parents[2] / "contracts/task-center.openapi.json").read_text())["components"]["schemas"]
        assert_contract(response, schemas["ProgressResponse"], schemas)

    def test_public_progress_keeps_unknown_condition_and_retry_distinct_from_task_failure(self):
        from core.operations.progress import build_progress_snapshot

        progress = build_progress_snapshot(41, 51, "account_completion", {
            "status": "partial_success", "result_summary": {"child_tasks": [
                {"task_id": 99, "task_type": "codex_retry", "status": "attention_required"}]},
        }, [])
        original = deepcopy(progress)
        with patch.object(operation_task_store, "get_run_progress", return_value=progress):
            response = client().get("/api/operations/41/runs/51/progress").get_json()["progress"]
        browser = next(item for item in response["main_steps"] if item["id"] == "browser")
        codex = next(item for item in response["main_steps"] if item["id"] == "codex_dispatch")
        self.assertEqual("unknown", browser["execution"]["condition"]["state"])
        self.assertEqual("unknown", browser["execution"]["retry"]["state"])
        self.assertEqual("failed", codex["execution"]["waits_for"][0]["status"])
        self.assertEqual(original, progress)

    def test_event_and_log_cursors_keep_zero_distinct_from_omitted(self):
        for route, method, field, default_limit in (("events", "list_task_events", "after_id", 200), ("logs", "read_task_run_log", "cursor", 500)):
            for cursor in (None, 0, 17):
                with self.subTest(route=route, cursor=cursor), patch.object(operation_task_store, method, return_value={"items": []}) as read:
                    args = {} if cursor is None else {field: cursor, "limit": 19}
                    result = client().get(f"/api/operations/41/runs/51/{route}", query_string=args)
                    self.assertEqual(200, result.status_code)
                    expected = {field: cursor, "limit": default_limit if cursor is None else 19}
                    if route == "events":
                        read.assert_called_once_with(41, run_id=51, **expected)
                    else:
                        read.assert_called_once_with(41, 51, **expected)
