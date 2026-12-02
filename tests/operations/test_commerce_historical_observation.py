"""历史交易诊断只使用持久结果及明确关联的请求证据。"""
from unittest import TestCase

from core.operations.diagnostics.adapters import commerce


class CommerceHistoricalObservationTests(TestCase):
    def _payment_run(self):
        return {"task_type": "extract_link", "task_id": 7, "id": 8, "execution_id": "payment-execution",
                "status": "partial_success", "result_summary": {
                    "provider_id": "lumen_flow", "payment_source": "xxsyun", "extraction_status": "succeeded",
                    "payment_status": "failed", "failure_code": "LINK_EXPIRED",
                }}

    def test_old_xxsyun_failure_code_keeps_provider_without_guessing_request_axes(self):
        run = self._payment_run()
        run["result_summary"].update(failure_stage="payment")
        diagnostic = commerce.historical_observation(run, [])
        cause = diagnostic["primary"]
        self.assertEqual("xxsyun_payment_link_expired", cause["reason_code"])
        self.assertEqual("LINK_EXPIRED", cause["evidence"]["upstream_code"])
        self.assertIsNone(cause["location"])
        self.assertEqual([], diagnostic["actions"])
        run["result_summary"]["payment_source"] = "native"
        self.assertIsNone(commerce.historical_observation(run, []))

    def test_only_bound_failure_request_supplies_http_and_location(self):
        run = self._payment_run()
        run["result_summary"]["failure_event_id"] = 9
        event = {"id": 9, "run_id": 8, "task_id": 7, "event_type": "request.failed", "stage": "payment", "detail": {
            "execution_id": "payment-execution", "provider": "xxsyun", "upstream_code": "LINK_EXPIRED",
            "operation": "independent_payment_query", "request_id": "fixture-request", "http_status": 422,
        }}
        cause = commerce.historical_observation(run, [event])["primary"]
        self.assertEqual("independent_payment_query", cause["location"]["operation"])
        self.assertEqual("fixture-request", cause["location"]["request_id"])
        self.assertEqual(422, cause["evidence"]["http_status"])
        self.assertEqual("9", cause["evidence"]["refs"][0]["event_id"])
        event["detail"]["execution_id"] = "previous-execution"
        cause = commerce.historical_observation(run, [event])["primary"]
        self.assertIsNone(cause["location"])
        self.assertNotIn("http_status", cause["evidence"])

    def test_old_sales_archive_code_is_related_without_fabricating_missing_write_error(self):
        run = {"task_type": "sales_sync", "task_id": 7, "id": 8, "status": "partial_success",
               "result_summary": {"failed_count": 1, "archive_failed_count": 1, "cause_code": "shop_http_error",
                                  "item_results": [[{"error_code": "shop_http_error"}, {"archive_error_code": "source_timeout"}]]}}
        diagnostic = commerce.historical_observation(run, [])
        self.assertIsNone(diagnostic["primary"])
        self.assertEqual([], diagnostic["issues"])
        self.assertEqual([("cleanup", "source_timeout")], [
            (cause["relation"], cause["reason_code"]) for cause in diagnostic["related_causes"]
        ])
        run["result_summary"]["archive_failed_count"] = 0
        self.assertIsNone(commerce.historical_observation(run, []))

    def test_secondary_nonfailed_or_cross_scope_nested_requests_do_not_supply_current_facts(self):
        invalid = [
            {"relation": relation} for relation in ("child", "historical", "recovered", "cleanup")
        ] + [
            {"status": "success"}, {"step_state": "success"}, {"state_after": "recovered"},
            {"business_result": "confirmed_success"}, {"recovered": True}, {"outcome": "confirmed_success"},
            {"run_id": 18}, {"task_id": 17}, {"execution_id": "previous-execution"},
            {"request_id": "different-request"}, {"scope": {"execution_id": "previous-execution"}},
        ]
        for legacy_key in ("request_diagnostics", "cause_diagnostics"):
            for conflict in invalid:
                with self.subTest(legacy_key=legacy_key, conflict=conflict):
                    run = self._payment_run()
                    run["result_summary"].update(request_id="current-request", **{legacy_key: {
                        "provider": "xxsyun", "upstream_code": "LINK_EXPIRED", "operation": "independent_payment_query",
                        "request_id": "current-request", "http_status": 422, "business_result": "confirmed_failure", **conflict,
                    }})
                    diagnostic = commerce.historical_observation(run, [])
                    self.assertEqual("xxsyun_payment_link_expired", diagnostic["primary"]["reason_code"])
                    self.assertIsNone(diagnostic["primary"]["location"])
                    self.assertNotIn("http_status", diagnostic["primary"]["evidence"])
                    self.assertEqual([], diagnostic["actions"])
