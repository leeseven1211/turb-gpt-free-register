"""派生地址认证租约、重入、候选代次与过期执行隔离。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from contextvars import copy_context
from datetime import datetime, timedelta, timezone
import inspect
import os
import subprocess
import sys
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.auth import email_guard as guard
from core.storage.email import address_allocations as store
from tests.support_pg import PostgresTestCase


from tests.storage_support import ancillary_record_facts


class OrdinaryEmailAuthGuardTestsCases1:
    def test_ordinary_address_never_queries_new_tables_and_preserves_signature(self):
        def remote(email: str, *, value: int = 3) -> dict:
            self.assertIsNone(guard.current_session())
            guard.checkpoint()
            self.assertIsNone(guard.begin_generation(100))
            self.assertIsNone(guard.observe_candidate("unused", {"recipient": email}))
            return {"ok": True, "value": value}

        wrapped = guard.serialize_email_auth(remote)
        with patch.object(store, "find_allocation", side_effect=AssertionError("普通地址不能查询新表")), patch.object(store, "acquire_otp_request") as acquire:
            self.assertEqual(wrapped("ordinary@example.test", value=4), {"ok": True, "value": 4})
        acquire.assert_not_called()
        self.assertEqual(inspect.signature(wrapped), inspect.signature(remote))
        self.assertIs(wrapped.__wrapped__, remote)

    def test_unknown_plus_address_retains_legacy_auth_path(self):
        wrapped = guard.serialize_email_auth(lambda email: {"ok": True})
        with (
            patch("core.email.derivation.find_binding", return_value=None),
            patch("core.email.email_butler.client.restore_local_account", return_value=None),
            patch("core.email.email_butler.client._restore_hme_context", return_value=None),
            patch("core.db.get_account_by_email", return_value=None),
            patch.object(store, "acquire_otp_request") as acquire,
        ):
            self.assertEqual(wrapped("ordinary+tag@example.test"), {"ok": True})
        acquire.assert_not_called()

    def test_all_remote_entrypoints_acquire_before_entering_original_body(self):
        from core.accounts.liveness.protocol.legacy import check_account_liveness, perform_recent_login
        from core.codex.oauth import run_codex_oauth
        from core.registration.dispatcher import run_registration
        from core.codex.roxy.oauth import run_roxy_chatgpt_account_action, run_roxy_codex_oauth
        from core.accounts.liveness.protocol.v2 import refresh_access_token as protocol_refresh
        from core.accounts.liveness.roxy.flow import refresh_access_token as roxy_refresh

        @contextmanager
        def denied(email):
            self.assertEqual(email, "derived+abc123@example.test")
            raise store.OtpLeaseBusy("认证执行正在占用")
            yield

        calls = (
            (run_registration, {"email": "derived+abc123@example.test", "name": "Fixture"}),
            (check_account_liveness, {"email": "derived+abc123@example.test"}),
            (run_codex_oauth, {"email": "derived+abc123@example.test", "force": True}),
            (run_roxy_chatgpt_account_action, {"email": "derived+abc123@example.test", "action": lambda _driver: None}),
            (run_roxy_codex_oauth, {"email": "derived+abc123@example.test", "force": True}),
            (perform_recent_login, {"session": Mock(), "email": "derived+abc123@example.test"}),
            (protocol_refresh, {"email": "derived+abc123@example.test"}),
            (roxy_refresh, {"email": "derived+abc123@example.test"}),
        )
        with patch.object(guard, "email_auth_session", side_effect=denied):
            for entry, kwargs in calls:
                with self.subTest(entry=entry.__name__), self.assertRaises(store.OtpLeaseBusy):
                    entry(**kwargs)

    def test_operation_gateway_guards_only_interactive_handlers_with_email(self):
        from core.operations import concurrency, task_gateway

        for family, email, expected in (("openai_interactive", "derived+abc123@example.test", True), ("completion_coordinator", "derived+abc123@example.test", False), ("maintenance", "derived+abc123@example.test", False), ("openai_interactive", "", False)):
            with self.subTest(family=family, email=bool(email)):
                result = task_gateway.OperationResult.success()
                execution = SimpleNamespace(claimed_run={"id": 1}, execution_id="guard-execution")
                with patch.object(concurrency, "current_execution", return_value=execution):
                    context = task_gateway.OperationHandlerContext({
                        "id": 1, "task_id": 2, "email_snapshot": email, "resource_family": family,
                    }, execution_id=execution.execution_id)
                context._finished = True
                context._last_result = result
                context.checkpoint = Mock()
                context.release_lease = Mock()
                session = SimpleNamespace(set_result=Mock())
                handler = Mock(return_value=result)
                # 此处验证已准入 worker 的邮箱保护；真实许可的抢占与 fence
                # 另由 execution_permits 集成测试覆盖。
                with (
                    patch.object(concurrency, "current_execution", return_value=execution),
                    patch.object(concurrency, "validate_execution", return_value=True) as validate,
                    patch.object(concurrency, "set_execution_state") as state,
                    patch.dict(task_gateway._OPERATION_HANDLERS, {"guard_test": handler}),
                    patch.object(task_gateway, "_operation", return_value=SimpleNamespace(claim_run=Mock(return_value={"id": 1}))),
                    patch.object(task_gateway, "OperationHandlerContext", return_value=context),
                    patch("core.operations.executor.operation_log_context", return_value=nullcontext()),
                    patch.object(task_gateway, "operation_context", return_value=nullcontext()),
                    patch.object(task_gateway, "_operation_handler_result_payload", return_value={"ok": True}),
                    patch.object(guard, "email_auth_session", return_value=nullcontext(session)) as scope,
                ):
                    self.assertEqual(task_gateway._execute_operation_handler("guard_test", 1), {"ok": True})
                validate.assert_called_once_with(execution)
                state.assert_called_once_with(execution, "cleaning")
                if expected:
                    scope.assert_called_once_with(email)
                    session.set_result.assert_called_once_with(result)
                else:
                    scope.assert_not_called()
                    session.set_result.assert_not_called()
                handler.assert_called_once_with(context)
                context.release_lease.assert_called_once()

    def test_gateway_defers_busy_email_without_failing_or_starting_remote_handler(self):
        from core.operations import concurrency, task_gateway

        @contextmanager
        def busy(_email):
            raise store.OtpLeaseBusy("该完整邮箱已有活跃认证执行")
            yield

        execution = SimpleNamespace(claimed_run={"id": 11}, execution_id="busy-guard-execution")
        with patch.object(concurrency, "current_execution", return_value=execution):
            context = task_gateway.OperationHandlerContext({
                "id": 11, "task_id": 12, "email_snapshot": "derived+abc123@example.test",
                "resource_family": "openai_interactive",
            }, execution_id=execution.execution_id)
        context.checkpoint = Mock()
        context.release_lease = Mock()
        context.is_cancel_requested = Mock(return_value=False)
        repository = SimpleNamespace(
            claim_run=Mock(return_value={"id": 11}),
            requeue_claimed_run=Mock(return_value={"status": "queued"}),
        )
        handler = Mock()
        with (
            patch.object(concurrency, "current_execution", return_value=execution),
            patch.object(concurrency, "validate_execution", return_value=True) as validate,
            patch.object(concurrency, "set_execution_state") as state,
            patch.dict(task_gateway._OPERATION_HANDLERS, {"guard_busy_test": handler}),
            patch.object(task_gateway, "_operation", return_value=repository),
            patch.object(task_gateway, "OperationHandlerContext", return_value=context),
            patch("core.operations.executor.operation_log_context", return_value=nullcontext()),
            patch.object(task_gateway, "operation_context", return_value=nullcontext()),
            patch.object(guard, "email_auth_session", side_effect=busy),
            patch.object(task_gateway, "notify_dispatch") as notify,
        ):
            result = task_gateway._execute_operation_handler("guard_busy_test", 11)
        self.assertEqual(result["status"], "deferred")
        validate.assert_called_once_with(execution)
        state.assert_called_once_with(execution, "cleaning")
        self.assertEqual(result["task_id"], 12)
        self.assertEqual(repository.requeue_claimed_run.call_args.kwargs["delay_seconds"], 1.0)
        self.assertEqual(repository.requeue_claimed_run.call_args.kwargs["execution_id"], execution.execution_id)
        handler.assert_not_called()
        context.release_lease.assert_called_once()
        notify.assert_called_once()
