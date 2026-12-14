"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.bulk_operations import adapters
from core.storage import records
from core.storage.operations import store
from tests.storage_support import bulk_record_facts
from tests.storage_support import native_retry_collection_work_facts as work_facts
from tests.storage_support import record_fixtures


class NativeRetryCollectionTestsPart3:
    def test_original_preconditions_and_unknown_outcomes_are_preserved(self):
        originals, targets = self.ready_retries("plan_check", count=9)
        with store._connect() as conn, conn.cursor() as cur:
            for index, changes in ((0, "status='deactivated'"), (1, "target_status='deactivated'"),
                    (4, "source_system='registration_jobs'"), (5, "source_system='account_action_tasks'"),
                    (6, "status='request_unknown'"), (7, "status='queued'")):
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET {changes} WHERE id=%s",
                            (originals[index]["task_id"],))
            cur.execute(f"""UPDATE {store._table('operation_runs')}
                SET result_summary='{{"status":"deactivated"}}'::jsonb WHERE id=%s""",
                (originals[2]["run_id"],))
            cur.execute(f"""UPDATE {store._table('operation_runs')}
                SET result_summary='{{"requested_status":"deactivated"}}'::jsonb WHERE id=%s""",
                (originals[3]["run_id"],))
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='request_unknown' WHERE id=%s",
                        (originals[6]["run_id"],))
            cur.execute(f"UPDATE {store._table('operation_runs')} SET status='running' WHERE id=%s",
                        (originals[8]["run_id"],))
            receipts = adapters.submit_chunk(conn, targets, self.context("plan_check"))
            self.assertEqual([row["disposition"] for row in receipts], [
                "not_executed", "not_executed", "not_executed", "not_executed",
                "not_executed", "not_executed", "created", "not_executed", "waiting_account"])
            for account_id in (1, 2, 3, 4, 5, 6, 8, 9):
                self.assertEqual(records.get_row(records.ACCOUNTS, account_id, conn=conn)["plan_check_status"], "failed")
            self.assertEqual(records.get_row(records.ACCOUNTS, 7, conn=conn)["plan_check_status"], "queued")

    def test_traditional_batch_projection_is_refreshed_after_native_retry(self):
        originals, targets = self.ready_retries("twofa_setup", count=1)
        batch = store.create_runtime_batch(batch_type="twofa_setup", title="isolated legacy batch",
                                           requested_count=1)
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {store._table('operation_batches')} SET status='failed',failed_count=1 WHERE id=%s",
                        (batch["id"],))
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET batch_id=%s WHERE id=%s",
                        (batch["id"], originals[0]["task_id"]))
            cur.execute(f"UPDATE {store._table('operation_runs')} SET batch_id=%s WHERE id=%s",
                        (batch["id"], originals[0]["run_id"]))
            receipt = adapters.submit_chunk(conn, targets, self.context("twofa_setup"))[0]
            self.assertEqual(receipt["disposition"], "created")
            cur.execute(f"SELECT status,queued_count,failed_count FROM {store._table('operation_batches')} WHERE id=%s",
                        (batch["id"],))
            self.assertEqual(dict(cur.fetchone()), {"status": "queued", "queued_count": 1, "failed_count": 0})
            cur.execute(f"SELECT batch_id FROM {store._table('operation_runs')} WHERE id=%s", (receipt["run_id"],))
            self.assertEqual(cur.fetchone()["batch_id"], batch["id"])

    def test_codex_submission_and_retry_refresh_promoted_updated_at(self):
        old_timestamp = "2000-01-01T00:00:00+00:00"
        with store._connect() as conn:
            records.patch_row(records.ACCOUNTS, 1, {"updated_at": old_timestamp}, conn=conn)
            first = adapters.submit_chunk(conn, [{"target_round_id": 1001, "account_id": 1}],
                                          self.context("codex_retry"))[0]
            first_account = records.get_row(records.ACCOUNTS, 1, conn=conn)
            self.assertEqual(first["disposition"], "created")
            self.assertGreater(first_account["updated_at"], old_timestamp)
            self.assertEqual(first_account["codex_active_run_id"], first["run_id"])
            with conn.cursor() as cur:
                cur.execute(f"UPDATE {store._table('operation_runs')} SET status='failed' WHERE id=%s",
                            (first["run_id"],))
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='failed' WHERE id=%s",
                            (first["task_id"],))
            records.patch_row(records.ACCOUNTS, 1, {"updated_at": old_timestamp,
                "codex_status": "success", "codex_credential_state": "valid"}, conn=conn)
            retry = adapters.submit_chunk(conn, [{"target_round_id": 11001, "account_id": 1,
                "source_task_id": first["task_id"]}], self.context("codex_retry"))[0]
            retry_account = records.get_row(records.ACCOUNTS, 1, conn=conn)
            self.assertEqual(retry["disposition"], "created")
            self.assertGreater(retry_account["updated_at"], old_timestamp)
            self.assertEqual(retry_account["codex_active_run_id"], retry["run_id"])
            self.assertEqual(retry_account["codex_status"], "success")
            self.assertEqual(retry_account["codex_credential_state"], "valid")

    def test_twenty_parent_retries_reconcile_without_per_target_sql_or_savepoints(self):
        from psycopg import Cursor
        originals, targets = self.ready_retries("twofa_setup", count=20)
        parents = []
        for index, original in enumerate(originals):
            parent = store.create_runtime_task(task_type="account_completion", account_id=None,
                email=f"parent-{index}@example.test", resource_family="completion_coordinator")
            parents.append(parent)
            with store._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {store._table('operation_runs')} SET status='partial_success' WHERE id=%s",
                            (parent["run"]["id"],))
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='partial_success' WHERE id=%s",
                            (parent["id"],))
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET parent_task_id=%s WHERE id=%s",
                            (parent["id"], original["task_id"]))
        statements = []
        execute = Cursor.execute

        def measured(cursor, query, params=None, **kwargs):
            statements.append(str(query))
            return execute(cursor, query, params, **kwargs)

        with work_facts.transaction_1(), patch.object(Cursor, "execute", measured):
            receipts = work_facts.twenty_parent_retries_reconcile_without_per_target_sql_or_savepoints_work_3(targets, self.context("twofa_setup"))
        self.assertEqual({row["disposition"] for row in receipts}, {"created"})
        self.assertLessEqual(len(statements), 32, f"{len(statements)} SQL")
        self.assertFalse(any("SAVEPOINT" in query for query in statements))
        for parent in parents:
            task = self.task_row(parent["id"])
            self.assertEqual(task["status"], "waiting")
            self.assertNotEqual(task["last_run_id"], parent["run"]["id"])
            old = store.get_run(parent["run"]["id"])
            self.assertEqual(old["status"], "partial_success")

    def test_twenty_password_handoffs_reconcile_without_per_target_sql_or_savepoints(self):
        from psycopg import Cursor
        originals, targets = self.ready_retries("password_setup", count=20)
        parents = []
        for index, original in enumerate(originals, 1):
            job_id = bulk_record_facts.create_registration_job( {"email": f"native-retry-{index}@example.test",
                "account_id": index, "status": "partial_success"})
            parent = store.create_runtime_task(task_type="registration_resume", account_id=None,
                email=f"native-retry-{index}@example.test", source_system="registration_chains",
                source_id=str(job_id), resource_family="registration_chain",
                data={"completion_handoff": {"task_id": original["task_id"], "run_id": original["run_id"],
                    "remaining_error": ""}})
            parents.append(parent)
            with store._connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {store._table('operation_runs')} SET status='partial_success',source_id=%s WHERE id=%s",
                            (str(job_id), parent["run"]["id"]))
                cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='partial_success' WHERE id=%s",
                            (parent["id"],))
        statements = []
        execute = Cursor.execute

        def measured(cursor, query, params=None, **kwargs):
            statements.append(str(query))
            return execute(cursor, query, params, **kwargs)

        with work_facts.transaction_1(), patch.object(Cursor, "execute", measured):
            receipts = work_facts.twenty_password_handoffs_reconcile_without_per_target_sql_or_savepoints_work_5(targets, self.context("password_setup"))
        self.assertEqual({row["disposition"] for row in receipts}, {"created"})
        self.assertLessEqual(len(statements), 34, f"{len(statements)} SQL")
        self.assertFalse(any("SAVEPOINT" in query for query in statements))
        for parent, child in zip(parents, receipts, strict=True):
            task = self.task_row(parent["id"])
            self.assertEqual(task["status"], "waiting")
            run = store.get_run(task["last_run_id"])
            self.assertEqual(run["result_summary"]["completion_handoff"]["run_id"], child["run_id"])
