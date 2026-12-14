"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import threading
import time
from contextlib import ExitStack, contextmanager
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.operations import concurrency, task_gateway
from core.storage import postgres, runtime_config
from core.storage.operations import store
from core.storage.operations import common as operation_common
from tests.storage_support import bulk_record_facts


class ExecutionPermitTestsPart4:
    def test_restart_registers_and_executes_existing_peripheral_queue_without_new_requests(self):
        from core.integrations.c2a import manual_sync, monitor as c2a_monitor
        from core.integrations.sub2api import manual_upload, monitor
        from core.maintenance import sentinel
        from webui import runtime

        self.policy(GLOBAL_TASK_WORKERS=3)
        types = ("sentinel_maintenance_check", "sub2api_scan", "sub2api_manual_upload", "c2a_session_reimport", "c2a_scan")
        tasks = [store.create_runtime_task(task_type=kind, account_id=None, email="", data={}) for kind in types]
        for kind in types:
            task_gateway.unregister_operation_handler(kind)
        handled = []

        def handler(context):
            handled.append(context.task_type)
            return task_gateway.OperationResult.success({"restart_recovered": True})

        stop_targets = (
            "core.proxy.pool.start", "core.registration.service.start_dispatcher",
            "core.browser.roxy.client.cleanup_orphaned_profiles", "core.registration.debug.cleanup_expired_artifacts",
            "core.accounts.deactivation.mail_scan.start_periodic_scanner",
            "core.accounts.token_refresh.start_periodic_refresher", "core.codex.token_refresh_service.start_periodic_refresher",
            "core.integrations.sub2api.jobs.start_periodic_sync", "core.integrations.sub2api.monitor.start_periodic_monitor",
            "core.integrations.c2a.monitor.start_periodic_monitor",
            "core.bulk_operations.service.start_workers",
            "core.accounts.auth_context_cleanup.start_periodic_cleanup", "core.operations.retention.start_periodic_cleanup",
            "core.email.email_butler.usage_reports.start_worker",
        )
        try:
            with ExitStack() as stack:
                stack.enter_context(patch.object(runtime, "_runtime_started", False))
                stack.enter_context(patch.object(runtime, "_runtime_started_at", None))
                stack.enter_context(patch.object(sentinel, "_handle_check", side_effect=handler))
                stack.enter_context(patch.object(monitor, "_handle_scan", side_effect=handler))
                stack.enter_context(patch.object(manual_upload, "_handle", side_effect=handler))
                stack.enter_context(patch.object(manual_sync, "_handle", side_effect=handler))
                stack.enter_context(patch.object(c2a_monitor, "_handle_scan", side_effect=handler))
                for target in stop_targets:
                    stack.enter_context(patch(target, return_value={}))
                service_sync_worker = stack.enter_context(
                    patch("core.email.email_butler.service_facts.start_worker")
                )
                stack.enter_context(patch.object(runtime.sms_provider, "start_cancel_worker"))
                stack.enter_context(patch.object(runtime.operation_task_store, "start_projection_worker"))
                stack.enter_context(patch.object(runtime.account_task_store, "start_dependency_dispatcher"))
                stack.enter_context(patch.object(runtime.codex_operation_service, "resume_queued", return_value=0))
                self.assertTrue(runtime.start_runtime())
                service_sync_worker.assert_called_once_with()
                deadline = time.monotonic() + 8
                while time.monotonic() < deadline:
                    states = [store.get_run(task["run"]["id"])["status"] for task in tasks]
                    if states == ["success"] * len(types) and not concurrency.active_execution_keys():
                        break
                    time.sleep(.05)
                self.assertEqual(["success"] * len(types), states)
                self.assertCountEqual(types, handled)
        finally:
            task_gateway.stop_dispatcher()
            for kind in types:
                task_gateway.unregister_operation_handler(kind)

    def test_policy_write_and_admission_share_one_transaction_lock(self):
        self.policy(GLOBAL_TASK_WORKERS=2)
        self.assertTrue(self.admit("already-running"))
        changed, commit = threading.Event(), threading.Event()

        def update():
            with runtime_config.transaction() as conn:
                runtime_config.write_values({"GLOBAL_TASK_WORKERS": "1"}, conn=conn, source="test")
                changed.set()
                self.assertTrue(commit.wait(5))

        def claim():
            self.assertTrue(changed.wait(5))
            return self.admit("config-racer", "plan_check")

        with ThreadPoolExecutor(max_workers=2) as pool:
            writer = pool.submit(update)
            self.assertTrue(changed.wait(5))
            claimant = pool.submit(claim)
            try:
                self.assertFalse(claimant.done())
            finally:
                commit.set()
            writer.result(timeout=5)
            result = claimant.result(timeout=5)
        self.assertFalse(result.admitted)
        self.assertIn("global_capacity", result.blocked_by)

    def test_concurrency_errors_have_fixed_classification_and_waits_are_not_failures(self):
        from core.operations.errors import classify_task_error

        for code in ("concurrency_policy_invalid", "concurrency_policy_missing", "scheduler_store_unavailable",
                     "executor_submit_failed", "permit_owner_lost"):
            with self.subTest(code=code):
                projected = classify_task_error(code, error_code=code)
                self.assertEqual(code, projected["code"])
                self.assertTrue(projected["is_error"])
                self.assertNotIn("UNK", projected["display_code"])
        for code in ("global_capacity", "type_capacity", "batch_capacity", "account_busy",
                     "execution_active", "fairness_turn", "concurrency_policy_migration_required"):
            with self.subTest(wait=code):
                projected = classify_task_error(code, error_code=code)
                self.assertEqual("task.pending", projected["code"])
                self.assertFalse(projected["is_error"])

    def test_active_deferred_execution_is_excluded_from_fairness_candidates(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        active = self.admit("old-maintenance", "maintenance_check")
        self.assertTrue(active)
        self.assertIn("execution_active", self.admit("old-maintenance", "maintenance_check").blocked_by)
        # maintenance 位于 token_refresh 之后；旧 active request 不能截走下一轮机会。
        following = self.admit("next-token", "token_refresh")
        self.assertTrue(following)
        concurrency.release_execution(following.context)
        self.assertTrue(self.admit("next-live", "live_check"))

    def test_batch_limit_is_observed_without_a_waiting_request(self):
        self.policy(GLOBAL_TASK_WORKERS=3)
        self.assertTrue(self.admit("registration-one", "registration_roxy", batch_key="registration:stable", batch_limit=2))
        self.assertTrue(self.admit("butler-one", "email_import", batch_key="butler-import:stable", batch_limit=4))
        limits = {row["key"]: row["limit"] for row in concurrency.get_concurrency_status()["batches"]}
        self.assertEqual(2, limits["registration:stable"])
        self.assertEqual(4, limits["butler-import:stable"])

    def test_legacy_registration_codex_worker_reuses_parent_at_global_one(self):
        from core import db
        from core.codex import retry_service, operation_service
        from core.registration import admission, service
        from core.storage import records

        self.policy(GLOBAL_TASK_WORKERS=1)
        account_id = bulk_record_facts.create_account( {"email": "fixture-codex@example.test", "access_token": "fixture-token"})
        job = db.create_job("outlook", batch_workers=1, data={"config_snapshot": {"registration_driver": "roxy"}})
        db._patch_job(job["id"], {"job_type": "codex_retry", "email": "fixture-codex@example.test", "account_id": account_id})
        seen = []

        def legacy(email, **kwargs):
            context = concurrency.current_execution()
            self.assertEqual("codex_retry", context.task_type)
            self.assertEqual(f"registration_job:{job['id']}", context.execution_key)
            self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
            seen.append(email)
            return {"status": "success", "ok": True}

        with patch.object(retry_service, "_run_worker_legacy", side_effect=legacy), patch.object(
            operation_service, "submit", side_effect=AssertionError("父许可内禁止入队并等待子任务")
        ) as submit:
            admission.run_job(job["id"], lambda: service._run_codex_retry_job(
                job["id"], job["log_file"], "fixture-codex@example.test", account_id,
            ))
        submit.assert_not_called()
        self.assertEqual(["fixture-codex@example.test"], seen)
        self.assertEqual("success", db.get_job(job["id"])["status"])
        self._await_permit_cleanup()
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_inline_codex_cannot_use_another_accounts_execution_permit(self):
        from core.codex import retry_service

        self.policy(GLOBAL_TASK_WORKERS=1)
        context = self.admit("owner-one", "codex_retry", claim=lambda conn, execution_id: {
            "id": 1, "email": "owner@example.test", "account_id": 4,
        }).context
        with concurrency.execution_scope(context), patch.object(retry_service.db, "get_account_by_email", return_value={"id": 5}), patch.object(
            retry_service, "_run_worker_legacy"
        ) as remote:
            with self.assertRaises(concurrency.ConcurrencyPolicyError) as caught:
                retry_service.run_worker("other@example.test")
        self.assertEqual("concurrency_policy_invalid", caught.exception.code)
        remote.assert_not_called()

    def test_dependency_callback_locks_run_before_task_and_cannot_deadlock_admission(self):
        from psycopg.rows import dict_row

        self.policy(GLOBAL_TASK_WORKERS=1)
        parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                           source_system="webui_runtime", resource_family="completion_coordinator")
        run_id, task_id = parent["run"]["id"], parent["id"]

        @contextmanager
        def callback_connection():
            with postgres.connect(row_factory=dict_row) as conn:
                conn.execute("SET application_name TO 'permit-dependency-lock-test'")
                yield conn

        with ThreadPoolExecutor(max_workers=1) as pool, patch.object(operation_common, "_connect", callback_connection):
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
                result = pool.submit(store.apply_task_dependency_result,
                                     parent_source_system="webui_runtime", parent_source_id=str(task_id),
                                     child_status="failed", expected_parent_run_id=run_id)
                deadline, waiting = time.monotonic() + 5, False
                while time.monotonic() < deadline:
                    with postgres.connect() as probe, probe.cursor() as probe_cur:
                        probe_cur.execute("SELECT EXISTS(SELECT 1 FROM pg_stat_activity WHERE application_name='permit-dependency-lock-test' AND wait_event_type='Lock')")
                        waiting = bool(probe_cur.fetchone()[0])
                    if waiting:
                        break
                    time.sleep(.02)
                self.assertTrue(waiting)
                # 回调正等 Run，此时不能已持 Task；准入认领可沿 Run→Task 继续。
                cur.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))
                self.assertEqual(task_id, cur.fetchone()[0])
            self.assertIsNotNone(result.result(timeout=5))

    def test_old_dependency_result_never_overwrites_a_retried_parent_generation(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        parent = store.create_runtime_task(task_type="account_completion", account_id=None, email="", data={},
                                           source_system="webui_runtime", resource_family="completion_coordinator")
        old_run = parent["run"]["id"]
        store.finish_run(old_run, status="partial_success")
        new_run = store.retry_runtime_task(parent["id"])
        result = store.apply_task_dependency_result(parent_source_system="webui_runtime", parent_source_id=str(parent["id"]),
                                                    child_status="failed", expected_parent_run_id=old_run)
        self.assertTrue(result["dependency_stale"])
        self.assertEqual("queued", store.get_run(new_run["id"])["status"])
