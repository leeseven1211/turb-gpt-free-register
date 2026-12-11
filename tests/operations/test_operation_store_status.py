"""当前尝试、状态筛选和队列互斥。"""
from core import account_task_store, operation_task_store
from core.storage import postgres as postgres_store
from tests.operations.support_operation_store import OperationStoreFixture


class OperationTaskStoreTests(OperationStoreFixture):
    def test_unified_task_list_supports_column_filters_and_facets(self):
        failed = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=101, email="column-filter@example.com", trigger="manual_bulk",
        )
        operation_task_store.finish_run(
            failed["run"]["id"], status="failed", message="OTP timeout", error="OTP timeout",
        )
        success = operation_task_store.create_runtime_task(
            task_type="plan_check", account_id=202, email="other@example.com", trigger="scheduled",
        )
        operation_task_store.finish_run(
            success["run"]["id"], status="success", message="套餐查询完成", result_summary={"current_plan_type": "free"},
        )

        result = operation_task_store.list_tasks(
            page_size=20,
            task_id=str(failed["id"]),
            target="101",
            target_status="failed",
            run_count="1",
            stage="complete",
            result="OTP",
        )
        self.assertEqual(1, result["total"])
        self.assertEqual(failed["id"], result["items"][0]["id"])
        self.assertEqual({"task_type", "status", "target_status", "stage", "run_count"}, set(result["facets"]))
        self.assertIn({"value": "live_check", "count": 1}, result["facets"]["task_type"])

    def test_account_step_states_are_projected_without_treating_running_as_success(self):
        legacy_task_id = account_task_store.create_task(
            task_type="account_setup_retry",
            account_id=None,
            email="step-state@example.com",
            trigger="manual",
        )
        account_task_store.start_task(legacy_task_id, message="开始补跑")
        account_task_store.append_event(
            legacy_task_id, stage="network", message="线路已分配", state="success",
        )
        account_task_store.append_event(
            legacy_task_id, stage="browser", message="正在重新登录", state="running",
        )
        account_task_store.append_event(
            legacy_task_id, stage="plan_check", message="已有套餐记录，跳过", state="skipped",
        )

        summary = operation_task_store.list_tasks(page_size=10, q="step-state@example.com")["items"][0]
        detail = operation_task_store.get_task(summary["id"])
        projected = {
            event["stage"]: event["event_type"]
            for event in detail["events"]
            if event["stage"] in {"network", "browser", "plan_check"}
        }
        self.assertEqual("stage.success", projected["network"])
        self.assertEqual("stage.running", projected["browser"])
        self.assertEqual("stage.skipped", projected["plan_check"])
        self.assertEqual("browser", detail["current_stage"])
        self.assertTrue(any(event["event_type"] == "run.running" for event in detail["events"]))
        self.assertTrue(all(event["run_id"] == detail["last_run_id"] for event in detail["events"]))

        with self.assertRaisesRegex(ValueError, "步骤状态"):
            account_task_store.append_event(
                legacy_task_id, stage="twofa", message="非法状态", state="done",
            )

    def test_runtime_prevents_duplicate_active_account_and_queued_cancel_is_terminal(self):
        account_id = self._seed_runtime_account()
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="runtime@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        with self.assertRaises(Exception):
            operation_task_store.create_runtime_task(
                task_type="codex_retry", account_id=account_id,
                email="runtime@example.com", trigger="duplicate",
            )

        cancelled = operation_task_store.request_run_cancel(run_id, reason="test cancel")
        self.assertEqual("cancelled", cancelled["status"])
        self.assertTrue(operation_task_store.is_run_cancel_requested(run_id, task["run"]["cancellation_token"]))
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("cancelled", detail["status"])
        self.assertEqual("complete", detail["current_stage"])
        self.assertEqual("run.cancel_requested", detail["events"][-1]["event_type"])

        replacement = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="runtime@example.com", trigger="after_cancel",
        )
        self.assertNotEqual(run_id, replacement["run"]["id"])

    def test_retry_creates_new_attempt_under_same_logical_task(self):
        account_id = self._seed_runtime_account("attempt@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="attempt@example.com", trigger="test",
        )
        first_run = int(task["run"]["id"])
        operation_task_store.finish_run(
            first_run, status="failed", error="temporary failure",
            result_summary={"ok": False},
        )
        second = operation_task_store.retry_runtime_task(int(task["id"]), trigger="manual_retry")
        self.assertEqual(2, second["run_no"])
        self.assertEqual(int(task["id"]), second["task_id"])
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual([1, 2], [run["run_no"] for run in detail["runs"]])
        self.assertEqual("queued", detail["status"])

    def test_retry_reopens_terminal_batch_and_clears_completed_time(self):
        account_id = self._seed_runtime_account("retry-batch@example.com")
        batch = operation_task_store.create_runtime_batch(
            batch_type="codex_retry", title="retry batch", requested_count=1, trigger="test",
        )
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="retry-batch@example.com", trigger="test", batch_id=int(batch["id"]),
        )
        operation_task_store.finish_run(int(task["run"]["id"]), status="failed", error="temporary failure")
        terminal = next(item for item in operation_task_store.list_batches() if item["id"] == batch["id"])
        self.assertEqual("failed", terminal["status"])
        self.assertIsNotNone(terminal["completed_at"])

        operation_task_store.retry_runtime_task(int(task["id"]), trigger="manual_retry")

        reopened = next(item for item in operation_task_store.list_batches() if item["id"] == batch["id"])
        self.assertEqual("queued", reopened["status"])
        self.assertEqual(1, reopened["queued_count"])
        self.assertIsNone(reopened["completed_at"])

    def test_active_retry_wins_over_stale_terminal_task_projection(self):
        account_id = self._seed_runtime_account("active-attempt@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="active-attempt@example.com", trigger="test",
        )
        first_run = int(task["run"]["id"])
        operation_task_store.finish_run(first_run, status="failed", error="old failure")
        second_run = operation_task_store.retry_runtime_task(int(task["id"]), trigger="manual_retry")
        second_run_id = int(second_run["id"])

        # Reproduce an older terminal write landing after the retry row was
        # created.  The active run is the authoritative read state.
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified("operation_tasks")}
                SET status='failed', current_stage='complete', completed_at='2026-08-25T10:02:00Z'
                WHERE id=%s
                """,
                (int(task["id"]),),
            )

        listed = operation_task_store.list_tasks(page_size=10, q="active-attempt@example.com")
        current = listed["items"][0]
        self.assertEqual("queued", current["status"])
        self.assertEqual("queued", current["current_stage"])
        self.assertEqual(second_run_id, int(current["last_run_id"]))
        self.assertIsNone(current["completed_at"])
        self.assertEqual(1, operation_task_store.list_tasks(
            page_size=10, q="active-attempt@example.com", status="queued",
        )["total"])
        self.assertEqual(1, operation_task_store.list_tasks(
            page_size=10, q="active-attempt@example.com", stage="queued",
        )["total"])
        self.assertEqual(0, operation_task_store.list_tasks(
            page_size=10, q="active-attempt@example.com", status="failed",
        )["total"])

        detail = operation_task_store.get_task(int(task["id"]), include_events=False)
        self.assertEqual("queued", detail["status"])
        self.assertEqual(second_run_id, int(detail["last_run_id"]))

        operation_task_store.claim_run(second_run_id, execution_id="active-worker", worker_pid=123)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified("operation_tasks")}
                SET status='partial_success', current_stage='complete', completed_at='2026-08-25T10:03:00Z'
                WHERE id=%s
                """,
                (int(task["id"]),),
            )
        running = operation_task_store.list_tasks(page_size=10, q="active-attempt@example.com")["items"][0]
        self.assertEqual("running", running["status"])
        self.assertEqual("preflight", running["current_stage"])
        self.assertIsNone(running["completed_at"])

    def test_compatibility_source_status_overrides_stale_operation_projection(self):
        legacy_task_id = account_task_store.create_task(
            task_type="deactivation_mail",
            account_id=None,
            email="compatibility-state@example.com",
            trigger="manual",
        )
        account_task_store.start_task(legacy_task_id, message="开始扫描")
        account_task_store.finish_task(
            legacy_task_id, status="success", message="扫描完成", result_summary={"detected": False},
        )
        projected = operation_task_store.list_tasks(
            page_size=10, q="compatibility-state@example.com",
        )["items"][0]
        run_id = int(projected["last_run_id"])

        # Reproduce a compatibility callback that left the unified projection
        # behind after the source task had already reached its terminal state.
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified('operation_runs')}
                SET status='running', progress_stage='queued', completed_at=NULL,
                    error_message='stale projection'
                WHERE id=%s
                """,
                (run_id,),
            )

            cur.execute(
                f"""
                UPDATE {postgres_store.qualified('operation_tasks')}
                SET status='running', current_stage='queued', completed_at=NULL
                WHERE id=%s
                """,
                (int(projected["id"]),),
            )

        listed = operation_task_store.list_tasks(
            page_size=10, q="compatibility-state@example.com",
        )["items"][0]
        self.assertEqual("success", listed["status"])
        self.assertEqual("complete", listed["current_stage"])
        self.assertTrue(listed["completed_at"])
        self.assertEqual(1, operation_task_store.list_tasks(
            page_size=10, q="compatibility-state@example.com", status="success",
        )["total"])
        self.assertEqual(0, operation_task_store.list_tasks(
            page_size=10, q="compatibility-state@example.com", status="running",
        )["total"])

        detail = operation_task_store.get_task(int(projected["id"]), include_events=False)
        self.assertEqual("success", detail["status"])
        self.assertEqual("complete", detail["current_stage"])
        self.assertEqual("success", detail["runs"][0]["status"])

        self.assertEqual(1, operation_task_store.repair_stale_compatibility_projections())
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"SELECT status FROM {postgres_store.qualified('operation_runs')} WHERE id=%s",
                (run_id,),
            )
            self.assertEqual("success", cur.fetchone()[0])
