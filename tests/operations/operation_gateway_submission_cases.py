"""任务提交、扫描派发、配置快照和终态写回用例。"""
from __future__ import annotations

import threading
from types import MappingProxyType
from core import db
from core.operations import task_gateway
from core.storage.operations import store as operation
from tests.operations.operation_gateway_test_support import _ConfigSnapshot


class GatewaySubmissionCases:
    def test_real_submission_scanner_terminal_and_business_writeback(self):
        account_id = self._runtime_account("synthetic-maintenance@example.test")
        handler_seen = threading.Event()
        seen: dict[str, object] = {}

        def handler(context):
            seen.update({
                "run_id": context.run_id,
                "source_system": context.source_system,
                "driver": context.config_snapshot.get("driver"),
                "revision": context.config_revision,
            })
            context.task_reporter.stage(
                "preflight", "success", "synthetic preflight complete",
            )
            with context.lease(ttl_seconds=120) as lease:
                self.assertTrue(lease.heartbeat(ttl_seconds=120))
                self.assertTrue(db.update_account_note(context.account_id, "synthetic writeback"))
                context.checkpoint()
            handler_seen.set()
            return task_gateway.OperationResult.success(
                {"business_writeback": "account.note"}, message="synthetic complete",
            )

        self._register(
            "synthetic_live_check",
            handler,
            source_systems=("synthetic_service",),
            config_allowlist={"driver": "SYNTHETIC_DRIVER"},
        )
        submission = task_gateway.submit_durable_operation(
            task_type="synthetic_live_check",
            account_id=account_id,
            email="synthetic-maintenance@example.test",
            source_system="synthetic_service",
            source_id="synthetic-live-check-1",
            idempotency_key="synthetic-live-check-1",
            config_snapshot=_ConfigSnapshot(MappingProxyType({
                "SYNTHETIC_DRIVER": "no-network",
                "UNRELATED_GLOBAL_SETTING": "must-not-persist",
                "NESTED_UNRELATED": MappingProxyType({"value": "no"}),
            })),
            dispatch=False,
        )

        self.assertTrue(submission["accepted"])
        self.assertFalse(submission["busy"])
        self.assertEqual("synthetic_service", submission["source_system"])
        self.assertEqual(41, submission["config_snapshot_revision"])
        self.assertEqual(1, task_gateway.dispatch_registered_once(limit=10))
        self.assertTrue(handler_seen.wait(5))
        run = self._wait_for_status(int(submission["run_id"]), {"success"})

        account = db.get_account(account_id)
        detail = operation.get_task(int(submission["task_id"]))
        self.assertEqual("synthetic writeback", account["note"])
        self.assertEqual("synthetic_service", run["source_system"])
        self.assertEqual("success", detail["status"])
        self.assertEqual("success", detail["runs"][0]["status"])
        self.assertEqual(41, seen["revision"])
        self.assertEqual("no-network", seen["driver"])
        self.assertNotIn("UNRELATED_GLOBAL_SETTING", run["data"]["config_snapshot"])
        self.assertNotIn("NESTED_UNRELATED", run["data"]["config_snapshot"])
        self.assertEqual([], operation.active_run_for_account(account_id) or [])

    def test_claimed_handler_context_includes_task_email_snapshot(self):
        account_id = self._runtime_account("claimed-context@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_context",
            account_id=account_id,
            email="claimed-context@example.test",
            source_system="synthetic_service",
            source_id="claimed-context-1",
        )

        claimed = operation.claim_run(
            int(task["run"]["id"]),
            execution_id="context-worker",
            worker_pid=123,
        )
        self.assertIsNotNone(claimed)
        context = task_gateway.OperationHandlerContext(
            claimed,
            execution_id="context-worker",
        )

        self.assertEqual("claimed-context@example.test", context.email)

    def test_new_accept_busy_false_but_idempotent_reuse_is_busy(self):
        first = task_gateway.submit_durable_operation(
            task_type="synthetic_dedupe",
            account_id=None,
            email="dedupe@example.test",
            source_system="synthetic_service",
            idempotency_key="dedupe-request-1",
            dispatch=False,
        )
        second = task_gateway.submit_durable_operation(
            task_type="synthetic_dedupe",
            account_id=None,
            email="dedupe@example.test",
            source_system="synthetic_service",
            idempotency_key="dedupe-request-1",
            dispatch=False,
        )
        self.assertTrue(first["accepted"])
        self.assertFalse(first["busy"])
        self.assertTrue(second["accepted"])
        self.assertTrue(second["reused"])
        self.assertTrue(second["busy"])
        self.assertEqual(first["task_id"], second["task_id"])
        self.assertEqual(first["run_id"], second["run_id"])

    def test_handler_return_value_matches_persisted_terminal_result(self):
        # Polling the database alone misses failures raised after finish_run
        # commits. Verify the executor's return value as well as DB state.
        for mode in ("returned", "finished"):
            with self.subTest(mode=mode):
                task_type = f"synthetic_result_{mode}"

                def handler(context, *, _mode=mode):
                    result = task_gateway.OperationResult.success({"receipt": _mode})
                    if _mode == "finished":
                        context.finish(result)
                        return None
                    return result

                self._register(task_type, handler)
                submission = task_gateway.submit_durable_operation(
                    task_type=task_type,
                    account_id=None,
                    email="synthetic-return@example.test",
                    idempotency_key=f"return-contract-{mode}",
                    dispatch=False,
                )
                result = task_gateway._execute_operation_handler(task_type, submission["run_id"])
                self.assertEqual("success", result["status"])
                self.assertEqual("success", result["database_status"])
                self.assertEqual("success", operation.get_run(submission["run_id"])["status"])
                self.settlement_fixture.wait_for_run_released(submission["run_id"])

    def test_mapping_result_normalization_has_safe_optional_defaults(self):
        result = task_gateway._coerce_operation_result(
            {"status": "success", "summary": {"receipt": "synthetic"}},
            status="failed", message="",
        )
        self.assertEqual("success", result.status)
        self.assertEqual({"receipt": "synthetic"}, result.summary)

    def test_unknown_result_keeps_specific_error_and_returns_failed_business_status(self):
        result = task_gateway._coerce_operation_result(
            {"status": "request_unknown", "message": "密码认证未完成", "error": "password_sentinel_failed"},
            message="",
        )
        self.assertEqual("password_sentinel_failed", result.error)
        context = type("ResultContext", (), {"finished": False, "task_id": 1, "run_id": 2, "source_system": "test"})()
        payload = task_gateway._operation_handler_result_payload(context, result)
        self.assertEqual("failed", payload["status"])
        self.assertEqual("attention_required", payload["database_status"])
        self.assertEqual("password_sentinel_failed", payload["error"])

    def test_config_allowlist_accepts_only_exact_password_policy_keys(self):
        values = MappingProxyType({
            "ACCOUNT_COMPLETION_PASSWORD_ENABLED": True,
            "ACCOUNT_PASSWORD_RESET_ENABLED": False,
            "ACCOUNT_PASSWORD_DRIVER": "roxy",
            "ACCOUNT_PASSWORD_PROXY_MODE": "registration",
            "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK": False,
            "ACCOUNT_PASSWORD_PROXY_PASSWORD": "must-never-copy",
        })
        snapshot = _ConfigSnapshot(values)
        projected = task_gateway.normalize_config_snapshot(
            snapshot,
            allowlist={
                "password_enabled": "ACCOUNT_COMPLETION_PASSWORD_ENABLED",
                "password_reset_enabled": "ACCOUNT_PASSWORD_RESET_ENABLED",
                "password_driver": "ACCOUNT_PASSWORD_DRIVER",
                "password_proxy_mode": "ACCOUNT_PASSWORD_PROXY_MODE",
                "auth_password_email_fallback": "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK",
            },
        )
        self.assertEqual("roxy", projected["password_driver"])
        self.assertNotIn("password_proxy_password", projected)
        with self.assertRaises(ValueError):
            task_gateway.normalize_config_snapshot(
                snapshot,
                allowlist={"password_proxy_password": "ACCOUNT_PASSWORD_PROXY_PASSWORD"},
            )
        with self.assertRaises(ValueError):
            task_gateway.normalize_config_snapshot(
                snapshot,
                allowlist={"PASSWORD_PROXY_PASSWORD": "ACCOUNT_PASSWORD_PROXY_MODE"},
            )

    def test_cancelled_queue_is_not_claimed_by_registered_handler(self):
        called = threading.Event()

        def handler(_context):
            called.set()
            return task_gateway.OperationResult.success()

        self._register("synthetic_cancel", handler, source_systems=("synthetic_service",))
        submission = task_gateway.submit_durable_operation(
            task_type="synthetic_cancel",
            account_id=None,
            email="cancel@example.test",
            source_system="synthetic_service",
            idempotency_key="cancel-request-1",
            dispatch=False,
        )
        cancelled = operation.request_run_cancel(int(submission["run_id"]), reason="test cancel")
        self.assertEqual("cancelled", cancelled["status"])
        self.assertEqual(0, task_gateway.dispatch_registered_once(limit=10))
        self.assertFalse(called.wait(0.2))
        self.assertEqual("cancelled", operation.get_run(int(submission["run_id"]))["status"])
