"""历史交易诊断只使用持久结果及明确关联的请求证据。"""
from unittest import TestCase

from core.operations.diagnostics.adapters import commerce


class CommerceHistoricalObservationTests(TestCase):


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
