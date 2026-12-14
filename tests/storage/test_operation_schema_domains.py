"""分 schema 验证任务兼容读取、混合更新和反向受理的真实 PostgreSQL 行为。"""
from unittest.mock import patch

from psycopg.errors import UndefinedTable

from tests.storage_support import record_fixtures as records
from core.storage.operations import bulk_terminate, store
from tests.storage_support import operation_schema_domains as facts
from tests.storage_support import operation_schema_work as work_facts
from tests.storage_support.orm_rows import query_count
from tests.support_pg import PostgresTestCase


class OperationSchemaDomainTests(PostgresTestCase):
    def setUp(self):
        self.operation_schema = self.enterContext(facts.separated_domains())
        self.account_id = records.create_account({
            "email": "schema-domain@example.test", "codex_status": "retrying",
            "access_token": "synthetic-test-token",
            "extra_json": {"account_password": "synthetic-password", "account_password_state": "confirmed"},
        })
        # 预热方言；后续 SQL 次数只统计原业务语句。
        records.snapshot_account(self.account_id)

    def job(self, status="success"):
        return records.create_registration_job({
            "email": "schema-domain@example.test", "status": status,
            "job_type": "registration", "created_at": "2026-12-01T00:00:00Z",
            "updated_at": "2026-12-01T00:00:00Z",
        })

    def test_compatibility_detail_and_both_progress_reads_use_main_job(self):
        job_id = self.job("failed")
        task_id, run_id = facts.task_with_run(source="registration_jobs", source_id=str(job_id),
                                            task_type="registration", status="running")
        # 复现旧映射：Job 和 Run 共用 turb 时，JOIN 指向不存在的任务域 Job。
        with work_facts.old_job_mapping():
            with self.assertRaisesRegex(UndefinedTable, f"{self.operation_schema}.registration_jobs"):
                store.get_task(task_id, include_events=False)
        with query_count() as queries:
            detail = store.get_task(task_id, include_events=False)
        self.assertEqual(queries.count, 3)
        self.assertEqual(detail["runs"][0]["status"], "failed")
        with query_count() as queries:
            progress = store.get_run_progress(task_id, run_id)
        self.assertEqual(queries.count, 3)
        self.assertEqual(progress["outcome"]["status"], "failed")
        with query_count() as queries:
            snapshots = store.get_registration_progress([job_id])
        self.assertEqual(queries.count, 3)
        self.assertIn(job_id, snapshots)
        self.assertEqual(snapshots[job_id]["progress"]["outcome"]["status"], "failed")

    def test_mixed_account_update_uses_task_guard_and_external_rollback(self):
        task_id, run_id = facts.task_with_run(account_id=self.account_id, status="cancelled")
        with work_facts.domain_transaction() as work:
            with self.assertRaisesRegex(ValueError, "外层回滚"):
                with work.savepoint(borrow_operation_connection=True):
                    with query_count() as queries:
                        work.project_codex({"id": run_id, "account_id": self.account_id, "status": "cancelled"})
                    self.assertEqual(queries.count, 1)
                    self.assertEqual(work.account_snapshot(self.account_id)["codex_status"], "stopped")
                    raise ValueError("外层回滚")
        self.assertEqual(facts.account_snapshot(self.account_id)["codex_status"], "retrying")
        facts.task_with_run(account_id=self.account_id)
        bulk_terminate.project_codex({"id": run_id, "account_id": self.account_id, "status": "cancelled"})
        self.assertEqual(facts.account_snapshot(self.account_id)["codex_status"], "retrying")

    def test_preflight_and_registration_reconciliation_read_main_records(self):
        child_id, child_run_id = facts.task_with_run(account_id=self.account_id, task_type="password_setup", status="success")
        parent_id, parent_run_id = facts.task_with_run(account_id=self.account_id, source="registration_jobs",
            source_id=str(self.job()), task_type="registration_resume", status="waiting",
            run_data={"completion_handoff": {"task_id": child_id, "run_id": child_run_id}})
        with work_facts.old_account_mapping():
            with self.assertRaisesRegex(UndefinedTable, f"{self.operation_schema}.registered_accounts"):
                with work_facts.domain_transaction() as work:
                    work.execution_facts([self.account_id], narrow_accounts=True, ordered_runs=True)
        with work_facts.domain_transaction() as work:
            with query_count() as queries:
                accounts, active, jobs = work.execution_facts([self.account_id], narrow_accounts=True, ordered_runs=True)
            self.assertEqual(queries.count, 3)
            self.assertEqual(accounts[self.account_id]["email"], "schema-domain@example.test")
            self.assertEqual(active[self.account_id]["id"], parent_run_id)
            self.assertEqual(jobs, [])
            with self.assertRaisesRegex(ValueError, "收口回滚"):
                with work.savepoint():
                    work.reconcile_registration(parent_run_ids=[parent_run_id])
                    self.assertEqual(work.run_snapshot(parent_run_id)["status"], "success")
                    raise ValueError("收口回滚")
        self.assertEqual(facts.run_snapshot(parent_run_id)["status"], "waiting")

    def test_account_and_codex_submission_reads_use_operation_schema(self):
        task_id, run_id = facts.task_with_run(account_id=self.account_id, source_id="schema-source")
        with work_facts.domain_transaction() as work, query_count() as queries:
            active = work.account_active_runs([self.account_id], "openai_interactive")
            prior = work.account_first_runs("native_operations", ["schema-source"])
            codex = work.codex_active_runs([self.account_id])
            reauthorization = work.reauthorization_runs([self.account_id])
            fences = work.refresh_fences([self.account_id])
            existing = work.existing_refresh_tasks(["schema-source"])
            changed = work.changed_email_accounts([self.account_id], "openai_interactive")
        self.assertEqual(queries.count, 7)
        self.assertEqual(active[self.account_id]["run_id"], run_id)
        self.assertEqual(prior[self.account_id]["task_id"], task_id)
        self.assertEqual(codex[self.account_id]["id"], run_id)
        self.assertEqual(reauthorization[self.account_id]["id"], run_id)
        self.assertEqual((fences, existing, changed), (set(), {}, {self.account_id}))

    def test_run_checkpoints_and_batch_creation_share_callers_transaction(self):
        task_id, run_id = facts.task_with_run(account_id=self.account_id)
        fence = {"run_id": run_id}
        country = {"run_id": run_id, "countries": {"CN": {"pending": True}}}
        refresh = {"run_id": run_id, "attempted": True}
        with work_facts.domain_transaction() as work:
            with self.assertRaisesRegex(ValueError, "预算回滚"):
                with work.savepoint(), query_count() as queries:
                    work.write_country_progress(fence, country)
                    work.write_plan_refresh(fence, refresh)
                    self.assertEqual(work.read_country_progress(fence), country)
                    self.assertEqual(work.read_plan_refresh(fence), refresh)
                    batch = work.create_codex_batch("codex_retry", 1, "test", "测试")
                    self.assertEqual(queries.count, 5)
                    self.assertIsNotNone(work.batch_snapshot(batch["id"]))
                    raise ValueError("预算回滚")
        run = facts.run_snapshot(run_id)
        self.assertNotIn("plan_country_progress", run["data"])
        self.assertIsNone(facts.batch_snapshot(batch["id"]))

    def test_batch_updates_and_mail_scan_guards_use_operation_schema(self):
        from core.storage.accounts import deactivation
        from core.storage.operations import bulk_retry_projection
        task_id, run_id = facts.task_with_run(account_id=self.account_id, source_id="mail-schema-source",
                                            task_type="deactivation_mail_scan")
        records.update_account(self.account_id, {"account_status": "deactivated", "codex_status": "deactivated"})
        with self.assertRaisesRegex(ValueError, "仍有任务正在执行"):
            deactivation.restore_account_after_deactivation(self.account_id, reason="测试确认")
        with work_facts.domain_transaction() as work:
            prior, active = work.deactivation_mail_runs([self.account_id], ["mail-schema-source"], first_run=True)
            self.assertEqual(prior["mail-schema-source"]["run_id"], run_id)
            self.assertEqual(active, {})
            with self.assertRaisesRegex(ValueError, "批次回滚"):
                with work.savepoint(), patch.object(bulk_retry_projection, "refresh_batches_many"):
                    batch = work.create_codex_batch("codex_retry", 1, "test", "测试")
                    work.finish_account_batch(batch["id"], [{"reason": "test"}])
                    work.finish_codex_batch(batch["id"], [], [])
                    result = {"skipped": [], "skipped_count": 0, "batch_id": batch["id"], "started": 1}
                    work.save_email_change_result(identity="split-request", fingerprint="synthetic", result=result)
                    metadata = work.read_email_change_request("split-request")
                    self.assertEqual(metadata["data"]["submission_result"], result)
                    raise ValueError("批次回滚")
        self.assertIsNone(facts.batch_snapshot(batch["id"]))
