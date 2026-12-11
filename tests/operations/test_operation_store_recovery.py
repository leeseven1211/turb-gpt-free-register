"""运行恢复、资源状态与任务归档。"""
from core import operation_task_store
from core.storage import postgres as postgres_store
from tests.operations.support_operation_store import OperationStoreFixture


class OperationTaskStoreTests(OperationStoreFixture):
    def test_terminate_preserves_unknown_remote_write_as_attention_required(self):
        account_id = self._seed_runtime_account("terminate-unknown@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="fixture_remote_write", account_id=account_id,
            email="terminate-unknown@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        execution_id = "remote-orphan-worker"
        operation_task_store.claim_run(run_id, execution_id=execution_id, worker_pid=123)
        lease_token = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation_task_store.record_remote_intent(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            action="fixture_remote_write",
        )

        terminated = operation_task_store.terminate_run(run_id, reason="用户确认终止远端未知任务")

        self.assertEqual("attention_required", terminated["status"])
        self.assertEqual("request_unknown", terminated["result_summary"]["outcome"])
        self.assertEqual("stopped", terminated["result_summary"]["requested_status"])
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("attention_required", detail["status"])
        self.assertEqual("run.attention_required", detail["events"][-1]["event_type"])

    def test_terminal_run_marks_unreleased_resource_for_reconciliation(self):
        account_id = self._seed_runtime_account("resource@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="resource@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="test", external_id="activation-orphan",
        )
        operation_task_store.finish_run(run_id, status="failed", error="provider disconnected")
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("reconciliation_required", detail["resources"][0]["state"])
        self.assertEqual("failed", detail["resources"][0]["detail"]["terminal_run_status"])
        self.assertEqual("run.failed", detail["events"][-1]["event_type"])

    def test_startup_recovery_interrupts_run_and_preserves_resource_for_reconciliation(self):
        account_id = self._seed_runtime_account("restart@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="restart@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        operation_task_store.claim_run(run_id, execution_id="lost-worker", worker_pid=123)
        operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation_task_store.register_resource(
            run_id, resource_type="sms_activation", provider="test", external_id="restart-activation",
        )
        # A valid lease belongs to another worker; only make this fixture an
        # orphan explicitly so startup recovery has an unambiguous target.
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified('operation_runs')}
                SET heartbeat_at=now() - interval '1 hour'
                WHERE id=%s
                """,
                (run_id,),
            )
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified('account_operation_leases')}
                SET expires_at=now() - interval '1 minute'
                WHERE run_id=%s
                """,
                (run_id,),
            )

        self.assertEqual(1, operation_task_store.recover_interrupted_runtime_runs())
        detail = operation_task_store.get_task(int(task["id"]))
        self.assertEqual("interrupted", detail["status"])
        self.assertEqual("run.interrupted", detail["events"][-1]["event_type"])
        self.assertEqual("reconciliation_required", detail["resources"][0]["state"])
        self.assertEqual("worker_restart", detail["resources"][0]["detail"]["reason"])
        self.assertTrue(operation_task_store.verify()["ok"])

    def test_startup_recovery_preserves_run_with_valid_other_worker_lease(self):
        account_id = self._seed_runtime_account("live-worker@example.com")
        task = operation_task_store.create_runtime_task(
            task_type="codex_retry", account_id=account_id,
            email="live-worker@example.com", trigger="test",
        )
        run_id = int(task["run"]["id"])
        operation_task_store.claim_run(run_id, execution_id="other-worker", worker_pid=456)
        lease = operation_task_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        self.assertTrue(lease)
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                UPDATE {postgres_store.qualified('operation_runs')}
                SET heartbeat_at=now() - interval '1 hour'
                WHERE id=%s
                """,
                (run_id,),
            )

        self.assertEqual(0, operation_task_store.recover_interrupted_runtime_runs())
        self.assertEqual("running", operation_task_store.get_run(run_id)["status"])

    def test_retention_deletes_only_expired_terminal_tasks_after_archive(self):
        expired = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=501,
            email="expired-retention@example.test", trigger="test",
        )
        operation_task_store.finish_run(expired["run"]["id"], status="success")
        recent = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=502,
            email="recent-retention@example.test", trigger="test",
        )
        operation_task_store.finish_run(recent["run"]["id"], status="success")
        uncertain = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=503,
            email="uncertain-retention@example.test", trigger="test",
        )
        operation_task_store.finish_run(uncertain["run"]["id"], status="failed")
        active = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=504,
            email="active-retention@example.test", trigger="test",
        )
        with postgres_store.connect() as conn, conn.cursor() as cur:
            tasks = postgres_store.qualified("operation_tasks")
            runs = postgres_store.qualified("operation_runs")
            cur.execute(
                f"UPDATE {tasks} SET completed_at=now() - interval '8 days' WHERE id IN (%s, %s)",
                (int(expired["id"]), int(uncertain["id"])),
            )
            cur.execute(
                f"UPDATE {runs} SET completed_at=now() - interval '8 days' WHERE task_id IN (%s, %s)",
                (int(expired["id"]), int(uncertain["id"])),
            )
            cur.execute(
                f"UPDATE {tasks} SET status='request_unknown' WHERE id=%s",
                (int(uncertain["id"]),),
            )

        archived = []
        result = operation_task_store.cleanup_terminal_history(
            retention_days=7,
            limit=100,
            archive=lambda snapshot: archived.append(snapshot),
        )

        self.assertEqual(1, result["deleted_tasks"])
        self.assertEqual([int(expired["id"])], [row["id"] for row in archived[0]["tasks"]])
        self.assertEqual(
            [str(expired["run"]["log_file"])],
            result["native_log_files"],
        )
        self.assertIsNone(operation_task_store.get_task(int(expired["id"])))
        self.assertIsNotNone(operation_task_store.get_task(int(recent["id"])))
        self.assertIsNotNone(operation_task_store.get_task(int(uncertain["id"])))
        self.assertIsNotNone(operation_task_store.get_task(int(active["id"])))

    def test_user_deleted_task_is_hidden_without_reappearing_after_projection_sync(self):
        task = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=505,
            email="user-delete@example.test", trigger="test",
        )
        operation_task_store.finish_run(task["run"]["id"], status="success")

        delete_tasks = getattr(operation_task_store, "delete_tasks", None)
        self.assertTrue(callable(delete_tasks))
        result = delete_tasks([int(task["id"])])

        self.assertEqual([int(task["id"])], result["deleted"])
        operation_task_store.reconcile_all()
        self.assertEqual([], operation_task_store.list_tasks(page_size=20, q="user-delete@example.test")["items"])
        self.assertIsNone(operation_task_store.get_task(int(task["id"])))

    def test_user_delete_skips_active_task(self):
        task = operation_task_store.create_runtime_task(
            task_type="live_check", account_id=506,
            email="user-delete-active@example.test", trigger="test",
        )

        delete_tasks = getattr(operation_task_store, "delete_tasks", None)
        self.assertTrue(callable(delete_tasks))
        result = delete_tasks([int(task["id"])])

        self.assertEqual([], result["deleted"])
        self.assertEqual("任务仍在执行，不能删除", result["skipped"][0]["error"])
        self.assertIsNotNone(operation_task_store.get_task(int(task["id"])))

    def test_retention_reports_more_work_after_deleting_expired_child(self):
        parent = operation_task_store.create_runtime_task(
            task_type="account_completion", account_id=601,
            email="retention-parent@example.test", trigger="test",
        )
        operation_task_store.finish_run(parent["run"]["id"], status="success")
        child = operation_task_store.create_runtime_task(
            task_type="plan_check", account_id=601,
            email="retention-parent@example.test", trigger="test",
            parent_task_id=int(parent["id"]),
        )
        operation_task_store.finish_run(child["run"]["id"], status="success")
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_tasks')} "
                "SET completed_at=now() - interval '8 days' WHERE id IN (%s, %s)",
                (int(parent["id"]), int(child["id"])),
            )
            cur.execute(
                f"UPDATE {postgres_store.qualified('operation_runs')} "
                "SET completed_at=now() - interval '8 days' WHERE task_id IN (%s, %s)",
                (int(parent["id"]), int(child["id"])),
            )

        first = operation_task_store.cleanup_terminal_history(
            retention_days=7, limit=100, archive=lambda snapshot: None,
        )
        second = operation_task_store.cleanup_terminal_history(
            retention_days=7, limit=100, archive=lambda snapshot: None,
        )

        self.assertEqual(1, first["deleted_tasks"])
        self.assertTrue(first["has_more"])
        self.assertEqual(1, second["deleted_tasks"])
        self.assertIsNone(operation_task_store.get_task(int(parent["id"])))
        self.assertIsNone(operation_task_store.get_task(int(child["id"])))
