"""任务列表移除原因筛选，仍保留结果关键词和详情诊断接口。"""
from tests.storage_support import internal_diagnostic_probes as probes
import logging
import unittest
from unittest.mock import patch

from flask import Flask

from core.operations import query_service
from core.storage.operations.store import _operation_task_where
from webui.routes.operations import create_operations_blueprint
from webui.runtime import WebUIContext


class DiagnosticFilterApiTests(unittest.TestCase):
    def test_item_pages_forward_fixed_run_and_bound_page_parameters(self):
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        http = app.test_client()
        path = '/api/operations/9007199254740993/runs/9007199254740995/diagnostic-items'
        with patch.object(query_service, 'list_diagnostic_items', create=True,
                          return_value={'items': [{'task_id': '9007199254740997'}], 'total': 200,
                                        'offset': 25, 'next_offset': 50}) as listing:
            response = http.get(path + '?kind=child_runs&offset=25&limit=25')
            self.assertEqual(200, response.status_code)
            self.assertEqual('9007199254740997', response.get_json()['items'][0]['task_id'])
            listing.assert_called_once_with(9007199254740993, 9007199254740995,
                                            kind='child_runs', offset=25, limit=25)
        with patch.object(query_service, 'list_diagnostic_items', create=True,
                          side_effect=LookupError('执行实例不存在')):
            self.assertEqual(404, http.get(path + '?kind=task_results').status_code)
        with patch.object(query_service, 'list_diagnostic_items', create=True,
                          side_effect=ValueError('分页参数无效')):
            self.assertEqual(400, http.get(path + '?kind=task_results&limit=101').status_code)

    def test_retired_reason_parameters_do_not_enter_the_list_query_contract(self):
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        with patch.object(query_service, "list_operations", return_value={"ok": True, "items": []}) as listing:
            response = app.test_client().get("/api/operations?stage=network&failure_step=twofa"
                "&reason_category=workflow&reason_code=twofa_prior_activation_unconfirmed"
                "&diagnostic_state=ready&include_diagnostic_facets=1")
        self.assertEqual(200, response.status_code)
        args = listing.call_args.args[0].store_arguments()
        self.assertEqual("network", args["stage"])
        retired = {"failure_step", "reason_category", "reason_code", "diagnostic_state", "include_diagnostic_facets"}
        self.assertTrue(retired.isdisjoint(args))

    def test_openapi_list_exposes_ordinary_filters_without_reason_coverage(self):
        import json
        from pathlib import Path

        contract = json.loads((Path(__file__).resolve().parents[2] / "contracts/task-center.openapi.json").read_text())
        parameters = {item["name"] for item in contract["paths"]["/api/operations"]["get"]["parameters"]}
        self.assertTrue({"stage", "result", "team_id", "include_facets"} <= parameters)
        self.assertTrue({"failure_step", "reason_category", "reason_code", "diagnostic_state",
                         "include_diagnostic_facets"}.isdisjoint(parameters))
        schemas = contract["components"]["schemas"]
        self.assertNotIn("diagnostic_coverage", schemas["OperationList"]["properties"])
        self.assertIn("diagnostic_state", schemas["OperationTask"]["properties"])
        self.assertIn("diagnostic_state", schemas["OperationRun"]["properties"])

    def test_visible_reason_label_is_a_sql_search_alternative(self):
        where, params = probes.operation_filter_observation(result="历史激活未确认")
        self.assertTrue(any("diagnostic_check" in expression for expression in where))
        self.assertIn(["twofa_prior_activation_unconfirmed"], params)

    def test_maintenance_routes_forward_preview_apply_and_status(self):
        from core.operations import diagnostic_maintenance
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        http = app.test_client()
        with patch.object(diagnostic_maintenance, 'preview_diagnostics', return_value={'manifest': {'entries': []}}) as preview:
            self.assertEqual(200, http.post('/api/operations/diagnostics/preview', json={'run_ids': ['9007199254740993']}).status_code)
            self.assertEqual(['9007199254740993'], preview.call_args.args[0])
        with patch.object(diagnostic_maintenance, 'apply_manifest', return_value={'manifest_id': '55'}) as apply:
            response = http.post('/api/operations/diagnostics/apply', json={'manifest': {'entries': []}}, headers={'Idempotency-Key': 'fixed'})
            self.assertEqual('55', response.get_json()['manifest_id'])
            self.assertEqual('fixed', apply.call_args.kwargs['idempotency_key'])
        with patch.object(diagnostic_maintenance, 'manifest_status', side_effect=LookupError('清单不存在')):
            self.assertEqual(404, http.get('/api/operations/diagnostics/manifests/55').status_code)
        with patch.object(diagnostic_maintenance, 'preview_undo', side_effect=ValueError('撤销条件已变化')):
            self.assertEqual(400, http.post('/api/operations/diagnostics/undo-preview', json={'audit_ids': ['8']}).status_code)
