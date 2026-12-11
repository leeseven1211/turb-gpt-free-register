"""维护任务注册、并发提交、启动恢复和排队取消用例。"""
from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.operations import executor as account_operation_executor
from core import db
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.operations import task_gateway
from core.storage.operations import store as operation


class MaintenanceGatewayLifecycleCases:
    def test_maintenance_registration_entrypoint_covers_all_native_types(self):
        self.assertTrue(
            {
                "live_check",
                "token_refresh",
                "plan_check",
                "deactivation_mail",
            }.issubset(set(task_gateway.registered_operation_types()))
        )

    def test_native_services_keep_compatibility_seams_without_legacy_consumers(self):
        common = account_operation_executor.executor
        self.assertIs(live_check_service._EXECUTOR, common)
        self.assertIs(plan_check_service._ACCOUNT_EXECUTOR, common)
        self.assertIsNot(plan_check_service._EXECUTOR, common)
        self.assertTrue(callable(plan_check_service._EXECUTOR.submit))
        for service in (deactivation_mail_service,):
            self.assertFalse(hasattr(service, "_EXECUTOR"), service.__name__)
            self.assertFalse(hasattr(service, "_ACCOUNT_EXECUTOR"), service.__name__)
        self.assertFalse(hasattr(deactivation_mail_service, "_HME_QUEUE"))
        self.assertFalse(hasattr(deactivation_mail_service, "_ensure_hme_coordinator"))

    def test_native_queued_run_survives_startup_recovery_until_dispatch(self):
        account_id = self._account("restart-maintenance@example.test")
        with patch.object(plan_check_service, "_query_account_plan", side_effect=AssertionError("not dispatched")):
            submitted = plan_check_service.enqueue_account_plan_check(
                account_id=account_id,
                email="restart-maintenance@example.test",
                access_token="synthetic-access-token",
                trigger="manual",
            )
            self.assertTrue(submitted["accepted"])
            self.assertEqual("queued", operation.get_run(submitted["run_id"])["status"])
            self.assertEqual(0, operation.recover_interrupted_runtime_runs())
            self.assertEqual("queued", operation.get_run(submitted["run_id"])["status"])
            operation.request_run_cancel(int(submitted["run_id"]), reason="test cleanup")

    def test_live_concurrent_enqueue_has_one_native_run_and_idempotent_retry_reuses_it(self):
        account_id = self._account("live-dedupe@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "resolve_driver", return_value="api"),
        ):
            barrier = threading.Barrier(2)

            def submit_once():
                barrier.wait(timeout=3)
                return live_check_service.enqueue_account_live_check(
                    account_id=account_id,
                    email="live-dedupe@example.test",
                    trigger="manual",
                )

            with ThreadPoolExecutor(max_workers=2) as pool:
                futures = [pool.submit(submit_once) for _ in range(2)]
                results = [future.result(timeout=5) for future in futures]

            self.assertEqual(1, sum(bool(item.get("accepted")) for item in results))
            self.assertEqual(1, sum(bool(item.get("busy")) for item in results))
            active = operation.active_run_for_account(account_id, "openai_interactive")
            self.assertIsNotNone(active)

        keyed_account_id = self._account("live-keyed@example.test")
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "resolve_driver", return_value="api"),
        ):
            keyed = live_check_service.enqueue_account_live_check(
                account_id=keyed_account_id,
                email="live-keyed@example.test",
                trigger="manual",
                idempotency_key="retry-request-1",
            )
            retry = live_check_service.enqueue_account_live_check(
                account_id=keyed_account_id,
                email="live-keyed@example.test",
                trigger="manual",
                idempotency_key="retry-request-1",
            )
        self.assertTrue(keyed["accepted"])
        self.assertFalse(keyed["busy"])
        self.assertTrue(retry["accepted"])
        self.assertFalse(retry["busy"])
        self.assertTrue(retry["reused"])
        self.assertEqual(keyed["task_id"], retry["task_id"])
        self.assertEqual(keyed["run_id"], retry["run_id"])

    def test_cancelled_queued_maintenance_run_is_not_claimed_or_executed(self):
        account_id = self._account("cancel-maintenance@example.test")
        with patch.object(plan_check_service, "_query_account_plan", side_effect=AssertionError("network must not run")):
            submitted = plan_check_service.enqueue_account_plan_check(
                account_id=account_id,
                email="cancel-maintenance@example.test",
                access_token="synthetic-access-token",
                trigger="manual",
            )
            cancelled = operation.request_run_cancel(int(submitted["run_id"]), reason="operator cancelled")
            self.assertEqual("cancelled", cancelled["status"])
            self.assertEqual(0, task_gateway.dispatch_registered_once(limit=20))

        self.assertEqual("cancelled", operation.get_run(submitted["run_id"])["status"])
        self.assertFalse(db.get_account(account_id).get("plan_check_ok"))
