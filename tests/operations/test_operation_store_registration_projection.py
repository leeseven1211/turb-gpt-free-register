"""注册与历史任务的兼容投影。"""
import json
from core import account_task_store, db, operation_task_store
from core.storage import postgres as postgres_store, records as record_store
from core.storage.operations import store as operation
from core.storage import registration
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support import record_fixtures


class OperationTaskStoreTests(OperationStoreFixture):
    def test_password_page_failures_keep_failed_status_and_unknown_receipt(self):
        for index, (task_type, code) in enumerate((
            ("token_refresh", "password_change_required"),
            ("live_check", "password_page_error"),
        )):
            account_id = self._seed_runtime_account(f"page-error-{index}@example.test")
            batch = operation_task_store.create_runtime_batch(
                batch_type=task_type, title="页面错误", requested_count=1, trigger="test",
            )
            task = operation_task_store.create_runtime_task(
                task_type=task_type, account_id=account_id,
                email=f"page-error-{index}@example.test", trigger="test", batch_id=int(batch["id"]),
            )
            run_id = int(task["run"]["id"])
            execution = f"page-error-{index}"
            operation_task_store.claim_run(run_id, execution_id=execution, worker_pid=123)
            lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
            operation_task_store.record_remote_intent(run_id, execution_id=execution, lease_token=lease, action="token_refresh")
            operation_task_store.record_remote_receipt(run_id, execution_id=execution, lease_token=lease, outcome="unknown", detail={"response_observed": False})
            completed = operation_task_store.finish_run(
                run_id, status="failed", error="密码页显示明确错误",
                result_summary={"cause_code": code, "status": "failed"},
                execution_id=execution, lease_token=lease,
            )
            self.assertEqual("failed", completed["status"])
            self.assertEqual("request_unknown", completed["result_summary"]["outcome"])
            self.assertEqual("unknown", completed["data"]["remote_intent"]["receipt_state"])
            self.assertFalse(completed["data"]["remote_receipt"]["detail"]["response_observed"])
            task_detail = operation_task_store.get_task(int(task["id"]))
            self.assertEqual("failed", task_detail["status"])
            self.assertEqual("retry", task_detail["next_actions"][0]["action"])
            filtered = operation_task_store.list_tasks(task_type=task_type, status="failed")
            self.assertIn(int(task["id"]), [row["id"] for row in filtered["items"]])
            batch_result = next(row for row in operation_task_store.list_batches() if row["id"] == batch["id"])
            self.assertEqual(1, batch_result["failed_count"])
            with postgres_store.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {postgres_store.qualified('operation_tasks')} SET completed_at=now() - interval '8 days' WHERE id=%s", (int(task["id"]),))
                cur.execute(f"UPDATE {postgres_store.qualified('operation_runs')} SET completed_at=now() - interval '8 days' WHERE id=%s", (run_id,))
            operation_task_store.cleanup_terminal_history(retention_days=7, limit=100, archive=lambda snapshot: None)
            self.assertIsNotNone(operation_task_store.get_task(int(task["id"])))
            retried = operation_task_store.retry_runtime_task(int(task["id"]))
            self.assertEqual("queued", retried["status"])
            self.assertEqual("unknown", operation_task_store.get_run(run_id)["data"]["remote_intent"]["receipt_state"])

    def test_password_page_failure_does_not_change_other_remote_unknown_tasks(self):
        for index, (task_type, status, cause) in enumerate((
            ("plan_check", "failed", "password_change_required"),
            ("registration_resume", "failed", "password_page_error"),
            ("token_refresh", "cancelled", "password_change_required"),
            ("token_refresh", "failed", "password_result_unknown"),
        )):
            account_id = self._seed_runtime_account(f"page-control-{index}@example.test")
            task = operation_task_store.create_runtime_task(
                task_type=task_type, account_id=account_id,
                email=f"page-control-{index}@example.test", trigger="test",
            )
            run_id = int(task["run"]["id"])
            execution = f"page-control-{index}"
            operation_task_store.claim_run(run_id, execution_id=execution, worker_pid=123)
            lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
            operation_task_store.record_remote_intent(run_id, execution_id=execution, lease_token=lease, action="token_refresh")
            operation_task_store.record_remote_receipt(run_id, execution_id=execution, lease_token=lease, outcome="unknown")
            completed = operation_task_store.finish_run(
                run_id, status=status, error="密码页显示明确错误", result_summary={"cause_code": cause},
                execution_id=execution, lease_token=lease,
            )
            self.assertEqual("attention_required", completed["status"])
            self.assertEqual("unknown", completed["data"]["remote_intent"]["receipt_state"])

    def test_password_page_failure_keeps_unknown_parent_reconciliation(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=None, email="parent-page@example.test",
            trigger="test", resource_family="completion_coordinator",
        )
        account_id = self._seed_runtime_account("child-page@example.test")
        child = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=account_id, email="child-page@example.test",
            trigger="test", parent_task_id=int(parent["id"]),
        )
        run_id = int(child["run"]["id"])
        operation_task_store.claim_run(run_id, execution_id="child-page", worker_pid=123)
        lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation_task_store.record_remote_intent(run_id, execution_id="child-page", lease_token=lease, action="token_refresh")
        operation_task_store.record_remote_receipt(run_id, execution_id="child-page", lease_token=lease, outcome="unknown")
        completed = operation_task_store.finish_run(
            run_id, status="failed", error="密码页显示明确错误", result_summary={"cause_code": "password_change_required"},
            execution_id="child-page", lease_token=lease,
        )
        self.assertEqual("failed", completed["status"])
        self.assertEqual("attention_required", operation_task_store.get_task(int(parent["id"]))["status"])

    def test_password_page_unknown_receipt_survives_successful_retry_retention(self):
        account_id = self._seed_runtime_account("page-retry-retention@example.test")
        task = operation_task_store.create_runtime_task(
            task_type="token_refresh", account_id=account_id,
            email="page-retry-retention@example.test", trigger="test",
        )
        run_id = int(task["run"]["id"])
        operation_task_store.claim_run(run_id, execution_id="page-old", worker_pid=123)
        lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation_task_store.record_remote_intent(run_id, execution_id="page-old", lease_token=lease, action="token_refresh")
        operation_task_store.record_remote_receipt(run_id, execution_id="page-old", lease_token=lease, outcome="unknown")
        operation_task_store.finish_run(
            run_id, status="failed", error="密码页显示明确错误", result_summary={"cause_code": "password_change_required"},
            execution_id="page-old", lease_token=lease,
        )
        retry = operation_task_store.retry_runtime_task(int(task["id"]))
        operation_task_store.finish_run(int(retry["id"]), status="success")
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {postgres_store.qualified('operation_tasks')} SET completed_at=now() - interval '8 days' WHERE id=%s", (int(task["id"]),))
            cur.execute(f"UPDATE {postgres_store.qualified('operation_runs')} SET completed_at=now() - interval '8 days' WHERE task_id=%s", (int(task["id"]),))
        archived = []
        operation_task_store.cleanup_terminal_history(retention_days=7, limit=100, archive=lambda snapshot: archived.append(snapshot))
        self.assertIsNotNone(operation_task_store.get_task(int(task["id"])))
        self.assertEqual("unknown", operation_task_store.get_run(run_id)["data"]["remote_intent"]["receipt_state"])

    def test_existing_projection_queue_is_locked_before_batch_sync(self):
        class RecordingCursor:
            def __init__(self):
                self.calls = []

            def execute(self, query, params=()):
                self.calls.append((query, params))

            def fetchone(self):
                return {"id": 9}

        cur = RecordingCursor()
        operation._lock_existing_projection_queue(cur, 9)

        self.assertEqual(1, len(cur.calls))
        self.assertIn("operation_projection_queue", cur.calls[0][0])
        self.assertIn("FOR UPDATE", cur.calls[0][0])
        self.assertEqual((9,), cur.calls[0][1])

    def test_registration_unknown_projection_keeps_confirmed_response_and_safe_cause(self):
        job = db.create_job("outlook")
        job_id = int(job["id"])
        attempt_id = int(job["attempt_id"])
        registration.advance_checkpoint(
            attempt_id, "password_confirmed", remote_identity_state="confirmed",
        )
        registration.mark_request_unknown(
            attempt_id, target="identity", identity_response_confirmed=True,
            detail={"cause_code": "email_otp_no_mail"},
        )
        pending_account_id = record_fixtures.create_account({
            "email": "pending-unknown@example.test",
            "access_token": "",
            "extra_json": json.dumps({"registration_checkpoint": "email_verification_pending"}),
        })
        db.update_job(
            job_id, status="request_unknown", error="request_unknown",
            email="pending-unknown@example.test", account_id=pending_account_id,
            completed_at="2026-10-08T12:00:00+00:00",
        )
        registration_run = registration.list_runs(attempt_id)[0]
        registration.finish_run(
            int(registration_run["id"]), status="request_unknown", error_code="request_unknown",
            error_message="request_unknown",
            result_summary={
                "outcome": "request_unknown", "cause_code": "email_otp_no_mail",
                "register_response_confirmed": True, "raw_response": "不可投影",
            },
        )
        operation_task_store.sync_registration_job(job_id)
        operation_task_store.sync_registration_job(job_id)

        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT id FROM {postgres_store.qualified('operation_tasks')} "
                "WHERE source_system='registration_chains' AND source_id=%s",
                (f"{job_id}:registration",),
            )
            task_id = int(cur.fetchone()[0])
        detail = operation_task_store.get_task(task_id, include_events=False)
        self.assertEqual("confirmed", detail["attempt"]["remote_identity_state"])
        self.assertEqual("request_unknown", detail["attempt"]["remote_account_state"])
        self.assertEqual("request_unknown", detail["target_status"])
        self.assertEqual([], detail["next_actions"])
        self.assertEqual("request_unknown", detail["result_summary"]["outcome"])
        self.assertEqual("email_otp_no_mail", detail["result_summary"]["cause_code"])
        self.assertTrue(detail["result_summary"]["register_response_confirmed"])
        self.assertNotIn("raw_response", detail["result_summary"])
        run = detail["runs"][-1]
        self.assertEqual("email_otp_no_mail", run["error_code"])
        self.assertEqual("email_otp_no_mail", run["result_summary"]["cause_code"])
        listed = operation_task_store.list_tasks(page_size=20)["items"]
        listed_task = next(item for item in listed if int(item["id"]) == task_id)
        self.assertEqual("email_otp_no_mail", listed_task["result_summary"]["cause_code"])

    def test_reconcile_is_idempotent_and_preserves_pending_registration_target(self):
        account_id, job_id = self._seed_pending_registration()
        batch_id = account_task_store.create_batch(
            action_type="account_setup_retry", trigger="manual", total_count=1,
        )
        legacy_task_id = account_task_store.create_task(
            task_type="account_setup_retry", account_id=account_id,
            email="pending@example.com", trigger="manual", batch_id=batch_id,
        )
        account_task_store.finish_task(
            legacy_task_id, status="failed", message="账号配置失败", error="停在 about-you",
        )

        operation_task_store.reconcile_all()
        first = operation_task_store.verify()
        operation_task_store.reconcile_all()
        second = operation_task_store.verify()

        self.assertTrue(first["ok"])
        self.assertEqual(first, second)
        self.assertEqual(1, first["checks"]["pending_email_verification_attempts"])
        rows = operation_task_store.list_tasks(page_size=20, q=str(account_id))["items"]
        registration = next(item for item in rows if item["task_type"] == "registration")
        wrong_entry = next(item for item in rows if item["task_type"] == "account_setup_retry")
        self.assertEqual("email_verification_pending", registration["target_status"])
        self.assertEqual("registration_resume", registration["next_actions"][0]["action"])
        self.assertEqual(job_id, registration["next_actions"][0]["source_job_id"])
        self.assertEqual("email_verification_pending", wrong_entry["target_status"])
        self.assertEqual("registration_resume", wrong_entry["next_actions"][0]["action"])

    def test_compatibility_resync_does_not_bump_task_updated_at_when_unchanged(self):
        account_id, job_id = self._seed_pending_registration()
        operation_task_store.reconcile_all()
        registration = operation_task_store.list_tasks(
            page_size=10, q=str(account_id), task_type="registration",
        )["items"][0]
        expected_updated_at = "2026-08-26T10:00:00+00:00"
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_tasks')} SET updated_at=%s WHERE id=%s",
                (expected_updated_at, int(registration["id"])),
            )

        operation_task_store.sync_registration_job(job_id)

        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT updated_at FROM {postgres_store.qualified('operation_tasks')} WHERE id=%s",
                (int(registration["id"]),),
            )
            self.assertEqual(expected_updated_at, cur.fetchone()[0].isoformat())
