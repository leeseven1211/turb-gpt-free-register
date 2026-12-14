"""服务入口只传业务条件，不拼接存储谓词。"""
import inspect
import unittest

from core.accounts import completion


class ReadRepositoryBoundaryTests(unittest.TestCase):
    def test_completion_guard_has_no_table_query(self):
        source = inspect.getsource(completion.active_registration_job)
        self.assertNotIn("list_rows", source)
        self.assertNotIn("where=", source)

    def test_registration_callers_have_no_table_query(self):
        from core.registration import job_stop, retry_reads

        for function in (job_stop.request_stop_batch, retry_reads._retry_jobs_by_ids):
            with self.subTest(function=function.__name__):
                source = inspect.getsource(function)
                self.assertNotIn("list_rows", source)
                self.assertNotIn("where=", source)

    def test_retry_full_read_keeps_empty_early_return_and_one_bulk_read(self):
        from unittest.mock import patch
        from core.storage.registration import job_retry_accounts

        with patch.object(job_retry_accounts.record_store, "list_rows", return_value=[{"id": 9, "data": "full"}]) as read:
            self.assertEqual({}, job_retry_accounts.read_retry_jobs([]))
            read.assert_not_called()
            self.assertEqual({9: {"id": 9, "data": "full"}}, job_retry_accounts.read_retry_jobs([9, 10]))
            read.assert_called_once()
            self.assertEqual(([9, 10],), read.call_args.kwargs["params"])

    def test_plan_claims_keep_conditional_update_and_the_submission_transaction(self):
        from core.accounts.plans import submission
        from tests.storage_support.repository_boundary_observation import observe_plan_claim

        facts = observe_plan_claim()
        self.assertEqual(({9}, "plan_check_busy", {}), facts['result'])
        self.assertEqual(1, facts['call_count'])
        self.assertTrue(facts['same_connection'])
        self.assertEqual([9, 10], facts['account_ids'])
        self.assertTrue(facts['has_conjunction'])
        self.assertIsNone(facts['http_status'])
        for name in ('claim_many', 'claim_retry_fallback', 'restore_retry_marker'):
            self.assertFalse(hasattr(submission, name))

    def test_business_query_and_projection_modules_do_not_export_sql(self):
        from core.accounts import query
        from core.email import resource_lifetime
        from core.operations import presentation
        from core.bulk_operations import preflight_policy

        self.assertFalse(hasattr(query, "compile_query"))
        self.assertFalse(hasattr(resource_lifetime, "eligibility_sql"))
        self.assertFalse(hasattr(presentation, "public_result_status_sql"))
        self.assertFalse(hasattr(preflight_policy, "sql_result_cases"))
