"""管理仓储总览、版本与查询开销。"""

from core.storage import admin_repository as repo
from tests.storage.admin_repository_support import AdminRepositoryFixture, _QueryCounter
from tests.storage_support import record_fixtures
from tests.storage_support.admin_dashboard_queries_row_facts1 import available_outlook_count


class AdminDashboardQueryTests(AdminRepositoryFixture):
    def test_revision_changes_when_state_changes_inside_same_second(self):
        before_accounts = repo.list_account_statuses(repo.PageRequest(page=1, page_size=20))
        account_id = before_accounts["items"][0]["id"]
        record_fixtures.update_account(
            account_id, {"plan_check_status": "running"}
        )
        after_accounts = repo.list_account_statuses(repo.PageRequest(page=1, page_size=20))
        self.assertNotEqual(before_accounts["revision"], after_accounts["revision"])

    def test_batch_activity_updates_without_waiting_for_catalog_expiry(self):
        before = repo.list_jobs(progress_detail=False)
        job_id = before["batch"].rows[0]["id"]
        self.assertEqual(0, before["status_counts"]["active"])
        record_fixtures.update_registration_job(job_id, {"status": "running"})
        after = repo.list_jobs(progress_detail=False)
        self.assertEqual(1, after["status_counts"]["active"])
        self.assertEqual(1, after["progress_batches"][0]["status_counts"]["active"])
        self.assertEqual("running", after["batch"].rows[0]["status"])

    def test_dashboard_uses_aggregates(self):
        result = repo.dashboard_aggregates()
        self.assertEqual(result["accounts"]["total"], 30)
        self.assertEqual(result["accounts"]["plans"]["free_trial_eligible"], 5)
        self.assertEqual(result["accounts"]["plans"]["free"], 15)
        self.assertEqual(result["jobs"]["total"], 45)
        self.assertEqual(result["codex"]["total"], 1)

    def test_dashboard_skips_email_status_sql_only_when_requested(self):
        expected_count = available_outlook_count()
        default = repo.dashboard_aggregates(public_status=True)
        pool = default.pop("email_status_rows")
        self.assertGreater(expected_count, 0)
        self.assertIn({"source": "outlook", "status": "available", "count": expected_count}, pool)

        with _QueryCounter() as counter:
            scoped = repo.dashboard_aggregates(public_status=True, include_email_status=False)

        self.assertEqual(scoped, default)
        self.assertFalse(any("email_pool_" in query for query in counter.queries))

    def test_all_admin_reads_have_bounded_query_counts(self):
        cases = {
            "accounts": lambda: repo.list_accounts(repo.PageRequest(1, 20, {})),
            "account_status": lambda: repo.list_account_statuses(repo.PageRequest(1, 20, {})),
            "email_pool": lambda: repo.list_email_pool(repo.PageRequest(1, 20, {"source": "all"})),
            "codex": lambda: repo.list_codex(repo.PageRequest(1, 20, {"archived": "0"})),
            "dashboard": repo.dashboard_aggregates,
        }
        for name, call in cases.items():
            with self.subTest(name=name), _QueryCounter() as counter:
                call()
            self.assertLessEqual(counter.count, 12, (name, counter.count))
