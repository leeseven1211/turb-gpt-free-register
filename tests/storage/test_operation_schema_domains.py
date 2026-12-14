"""分 schema 验证任务兼容读取、混合更新和反向受理的真实 PostgreSQL 行为。"""
from contextlib import nullcontext
from unittest.mock import patch

from psycopg.errors import UndefinedTable

from core.storage import records
from core.storage.accounts import bulk_submission as account_submission
from core.storage.accounts import email_change_submission, plan_countries, plan_refresh
from core.storage.codex import bulk_submission as codex_submission
from core.storage.operations import bulk_preflight, bulk_retry_registration, bulk_terminate, common, store
from tests.storage_support import operation_schema_domains as facts
from tests.storage_support.orm_rows import query_count
from tests.support_pg import PostgresTestCase


class OperationSchemaDomainTests(PostgresTestCase):
    def setUp(self):
        self.operation_schema = self.enterContext(facts.separated_domains())
        self.account_id = records.insert_row(records.ACCOUNTS, {
            "email": "schema-domain@example.test", "codex_status": "retrying",
            "access_token": "synthetic-test-token",
            "extra_json": {"account_password": "synthetic-password", "account_password_state": "confirmed"},
        })
        # 预热方言；后续 SQL 次数只统计原业务语句。
        records.get_row(records.ACCOUNTS, self.account_id)

    def job(self, status="success"):
        return records.insert_row(records.JOBS, {
            "email": "schema-domain@example.test", "status": status,
            "job_type": "registration", "created_at": "2026-12-01T00:00:00Z",
            "updated_at": "2026-12-01T00:00:00Z",
        })

    def test_compatibility_detail_and_both_progress_reads_use_main_job(self):
        job_id = self.job("failed")
        task_id, run_id = facts.task_with_run(source="registration_jobs", source_id=str(job_id),
                                            task_type="registration", status="running")
        from core.storage.orm import operation_compatibility
        from core.storage.orm.record_entities import record_model
        # 复现旧映射：Job 和 Run 共用 turb 时，JOIN 指向不存在的任务域 Job。
        with patch.object(operation_compatibility, "record_model", lambda spec, **ignored: record_model(spec)):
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
        with common._connect() as conn:
            with self.assertRaisesRegex(ValueError, "外层回滚"):
                with conn.transaction(), patch.object(common, "_connect", lambda: nullcontext(conn)):
                    with query_count() as queries:
                        bulk_terminate.project_codex({"id": run_id, "account_id": self.account_id, "status": "cancelled"})
                    self.assertEqual(queries.count, 1)
                    self.assertEqual(facts.fact("registered_accounts", self.account_id, conn=conn)["codex_status"], "stopped")
                    raise ValueError("外层回滚")
        self.assertEqual(facts.fact("registered_accounts", self.account_id)["codex_status"], "retrying")
        facts.task_with_run(account_id=self.account_id)
        bulk_terminate.project_codex({"id": run_id, "account_id": self.account_id, "status": "cancelled"})
        self.assertEqual(facts.fact("registered_accounts", self.account_id)["codex_status"], "retrying")

    def test_preflight_and_registration_reconciliation_read_main_records(self):
        child_id, child_run_id = facts.task_with_run(account_id=self.account_id, task_type="password_setup", status="success")
        parent_id, parent_run_id = facts.task_with_run(account_id=self.account_id, source="registration_jobs",
            source_id=str(self.job()), task_type="registration_resume", status="waiting",
            run_data={"completion_handoff": {"task_id": child_id, "run_id": child_run_id}})
        from core.storage.orm.record_entities import record_model
        with patch.object(bulk_preflight, "Account", record_model(records.ACCOUNTS)):
            with self.assertRaisesRegex(UndefinedTable, f"{self.operation_schema}.registered_accounts"):
                with common._connect() as conn:
                    bulk_preflight.execution_facts(conn, [self.account_id], narrow_accounts=True, ordered_runs=True)
        with common._connect() as conn:
            with query_count() as queries:
                accounts, active, jobs = bulk_preflight.execution_facts(conn, [self.account_id], narrow_accounts=True, ordered_runs=True)
            self.assertEqual(queries.count, 3)
            self.assertEqual(accounts[self.account_id]["email"], "schema-domain@example.test")
            self.assertEqual(active[self.account_id]["id"], parent_run_id)
            self.assertEqual(jobs, [])
            with self.assertRaisesRegex(ValueError, "收口回滚"):
                with conn.transaction(), conn.cursor() as cur:
                    bulk_retry_registration.reconcile_registration_many(cur, parent_run_ids=[parent_run_id])
                    self.assertEqual(facts.fact("operation_runs", parent_run_id, operation=True, conn=conn)["status"], "success")
                    raise ValueError("收口回滚")
        self.assertEqual(facts.fact("operation_runs", parent_run_id, operation=True)["status"], "waiting")

    def test_account_and_codex_submission_reads_use_operation_schema(self):
        task_id, run_id = facts.task_with_run(account_id=self.account_id, source_id="schema-source")
        with common._connect() as conn, query_count() as queries:
            active = account_submission._active_runs_for_accounts(conn, [self.account_id], "openai_interactive")
            prior = account_submission._first_runs_for_sources(conn, "native_operations", ["schema-source"])
            codex = codex_submission.active_runs(conn, [self.account_id])
            reauthorization = codex_submission.reauthorization_runs(conn, [self.account_id])
            fences = codex_submission.refresh_fences(conn, [self.account_id])
            existing = codex_submission.existing_refresh_tasks(conn, ["schema-source"])
            changed = email_change_submission.active_account_ids(conn, [self.account_id], "openai_interactive")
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
        with common._connect() as conn:
            with self.assertRaisesRegex(ValueError, "预算回滚"):
                with conn.transaction(), query_count() as queries:
                    plan_countries._write_progress(conn, fence, country)
                    plan_refresh._write(conn, fence, refresh)
                    self.assertEqual(plan_countries._read_progress(conn, fence), country)
                    self.assertEqual(plan_refresh._read(conn, fence), refresh)
                    batch = codex_submission.create_batch(conn, "codex_retry", 1, "test", "测试")
                    self.assertEqual(queries.count, 5)
                    self.assertIsNotNone(facts.fact("operation_batches", batch["id"], operation=True, conn=conn))
                    raise ValueError("预算回滚")
        run = facts.fact("operation_runs", run_id, operation=True)
        self.assertNotIn("plan_country_progress", run["data"])
        self.assertIsNone(facts.fact("operation_batches", batch["id"], operation=True))

    def test_batch_updates_and_mail_scan_guards_use_operation_schema(self):
        from core.storage.accounts import deactivation, deactivation_mail
        from core.storage.operations import bulk_retry_projection
        task_id, run_id = facts.task_with_run(account_id=self.account_id, source_id="mail-schema-source",
                                            task_type="deactivation_mail_scan")
        records.patch_row(records.ACCOUNTS, self.account_id, {"account_status": "deactivated", "codex_status": "deactivated"})
        with self.assertRaisesRegex(ValueError, "仍有任务正在执行"):
            deactivation.restore_account_after_deactivation(self.account_id, reason="测试确认")
        with common._connect() as conn:
            prior, active = deactivation_mail.submission_runs([self.account_id], ["mail-schema-source"], first_run=True, conn=conn)
            self.assertEqual(prior["mail-schema-source"]["run_id"], run_id)
            self.assertEqual(active, {})
            with self.assertRaisesRegex(ValueError, "批次回滚"):
                with conn.transaction(), patch.object(bulk_retry_projection, "refresh_batches_many"):
                    batch = codex_submission.create_batch(conn, "codex_retry", 1, "test", "测试")
                    account_submission._finish_batch(conn, batch["id"], [{"reason": "test"}])
                    codex_submission.finish_batch(conn, batch["id"], [], [])
                    result = {"skipped": [], "skipped_count": 0, "batch_id": batch["id"], "started": 1}
                    email_change_submission.save_result(conn, identity="split-request", fingerprint="synthetic", result=result)
                    metadata = email_change_submission.lock_and_read_request(conn, "split-request")
                    self.assertEqual(metadata["data"]["submission_result"], result)
                    raise ValueError("批次回滚")
        self.assertIsNone(facts.fact("operation_batches", batch["id"], operation=True))
