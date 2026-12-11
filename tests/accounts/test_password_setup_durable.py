"""纯协议补密码的执行、准入和持久任务接入。"""

from contextlib import ExitStack
import os
from unittest.mock import patch

from core.operations import task_gateway
from core.storage import records
from core.storage.operations import store as operation_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime


class PasswordSetupDurableIntegrationTests(PostgresTestCase):
    def setUp(self):
        operation_store.reset_ready()
        operation_store.init()
        self.settlement_fixture = install_native_settlement_fixture(self)

    def test_native_cooldown_diagnostics_survive_persisted_run_readback(self):
        account_id = records.insert_row(
            records.ACCOUNTS,
            {"email": "durable-cooldown@example.test"},
        )
        created = operation_store.create_runtime_task(
            task_type="password_setup",
            account_id=account_id,
            email="durable-cooldown@example.test",
            source_system="webui_runtime",
            resource_family="openai_interactive",
            data={"steps": ["password"]},
        )
        run_id = int(created["run"]["id"])
        operation_store.claim_run(run_id, execution_id="fixture-owner", worker_pid=os.getpid())
        lease = operation_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        diagnostics = {
            "endpoint": "password_reset",
            "operation": "password_reset",
            "source": "native_password_reset",
            "stage": "reset",
            "http_status": 429,
            "remote_error_code": "sensitive_action_cooldown",
            "cooldownAction": "password_change",
            "retryAfter": "120",
            "unlockAt": "2026-11-27T12:00:00Z",
            "private_token": "fixture-private-token",
            "body": "fixture-private-body",
        }
        operation_store.finish_run(
            run_id,
            execution_id="fixture-owner",
            lease_token=lease,
            status="failed",
            result_summary={
                "password_setup": {
                    "ok": False,
                    "cause_diagnostics": diagnostics,
                },
            },
        )

        persisted = operation_store.get_run(run_id)
        stored = persisted["result_summary"]["password_setup"]["cause_diagnostics"]
        self.assertEqual("password_change", stored["cooldownAction"])
        self.assertEqual("120", stored["retryAfter"])
        self.assertEqual("2026-11-27T12:00:00Z", stored["unlockAt"])
        self.assertNotIn("fixture-private-token", repr(persisted))
        self.assertNotIn("fixture-private-body", repr(persisted))

    def finish_partial(
        self,
        *,
        task_type="account_setup_retry",
        source="webui_runtime",
        saved=True,
        failed_state="rejected",
        omit_evidence=False,
        mailbox_password=False,
        reconcile=False,
    ):
        self.guard_case_no = getattr(self, "guard_case_no", 0) + 1
        email = f"guard-password-{self.guard_case_no}@example.test"
        account_id = records.insert_row(
            records.ACCOUNTS,
            {
                "email": email,
                "extra_json": {"account_password": "fixture-password"} if saved else {},
                **({"password": "fixture-mailbox-password"} if mailbox_password else {}),
            },
        )
        created = operation_store.create_runtime_task(
            task_type=task_type,
            account_id=account_id,
            email=email,
            source_system=source,
            resource_family="openai_interactive",
            data={"steps": ["password", "twofa"]},
        )
        run_id = int(created["run"]["id"])
        operation_store.claim_run(run_id, execution_id="fixture-owner", worker_pid=os.getpid())
        lease = operation_store.acquire_account_lease(account_id=account_id, run_id=run_id)
        fence = {"execution_id": "fixture-owner", "lease_token": lease}
        operation_store.record_remote_intent(run_id, **fence, action="account_setup", request_id="fixture-setup")
        evidence = [
            {"step": "password", "ok": True, "receipt_state": "confirmed"},
            {"step": "twofa", "ok": False, "receipt_state": failed_state},
        ]
        operation_store.record_remote_receipt(
            run_id,
            **fence,
            outcome="confirmed",
            action="account_setup",
            request_id="fixture-setup",
            detail={
                "remote_result_confirmed": True,
                "local_business_writeback_confirmed": True,
                "local_readback_confirmed": True,
                "setup_step_receipts": evidence,
            },
        )
        return operation_store.finish_run(
            run_id,
            **fence,
            status="partial_success",
            result_summary={
                "password_driver": "protocol",
                "setup_step_receipts": [] if omit_evidence else evidence,
                "reconcile_required": reconcile,
            },
        )

    def test_partial_guard_keeps_other_task_types_and_unconfirmed_evidence_protected(self):
        for change in (
            {"task_type": "registration"},
            {"task_type": "password_change"},
            {"source": "native_operations"},
            {"saved": False},
            {"failed_state": "unknown"},
            {"omit_evidence": True},
            {"saved": False, "mailbox_password": True},
            {"reconcile": True},
        ):
            with self.subTest(change=change):
                result = self.finish_partial(**change)
                self.assertEqual("attention_required", result["status"])

    def test_native_password_setup_passes_real_execution_and_account_lease_fence(self):
        account_id = records.insert_row(
            records.ACCOUNTS,
            {
                "email": "durable-password@example.test",
                "access_token": "fixture-at",
                "extra_json": {"account_password": "fixture-password", "account_password_state": "confirmed"},
            },
        )
        observed = []

        def setup(_email, **kwargs):
            observed.append(kwargs)
            return {
                "ok": True,
                "status": "success",
                "password_driver": "protocol",
                "browser_opened": False,
                "password_setup": {
                    "ok": True,
                    "status": "success",
                    "remote_receipt_state": "confirmed",
                },
            }

        with ExitStack() as stack:
            stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
            for name in ("_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS", "_DISPATCH_HANDLERS"):
                stack.enter_context(patch.dict(getattr(task_gateway, name), {}))
            task_gateway.register_operation_handler(
                "password_setup",
                runtime._handle_native_account_setup,
                source_systems=("webui_runtime",),
                config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
            )
            stack.enter_context(patch.object(runtime.codex_retry_service, "run_twofa_worker", side_effect=setup))
            queued = task_gateway.submit_durable_operation(
                task_type="password_setup",
                account_id=account_id,
                email="durable-password@example.test",
                source_system="webui_runtime",
                source_id="fixture-password-setup",
                resource_family="openai_interactive",
                data={"steps": ["password"]},
                config_snapshot={"password_driver": "protocol"},
                config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
                dispatch=False,
            )
            result = task_gateway._execute_operation_handler("password_setup", int(queued["run_id"]))
            self.settlement_fixture.wait_for_run_released(int(queued["run_id"]))
        self.assertEqual("success", result["status"], result)
        self.assertEqual("protocol", observed[0]["password_driver_override"])
        self.assertEqual(queued["run_id"], observed[0]["execution_fence"]["run_id"])
        self.assertTrue(observed[0]["execution_fence"]["execution_id"])
        self.assertTrue(observed[0]["execution_fence"]["lease_token"])
        persisted = operation_store.get_run(int(queued["run_id"]))
        self.assertEqual("confirmed", persisted["data"]["remote_intent"]["receipt_state"])

    def test_native_confirmed_partial_keeps_step_evidence_and_partial_terminal(self):
        account_id = records.insert_row(
            records.ACCOUNTS,
            {
                "email": "partial-password@example.test",
                "access_token": "fixture-at",
                "extra_json": {"account_password": "fixture-password", "account_password_state": "confirmed"},
            },
        )
        outcome = {
            "ok": False,
            "status": "partial_success",
            "password_driver": "protocol",
            "browser_opened": False,
            "password_setup": {
                "ok": True,
                "status": "success",
                "remote_receipt_state": "confirmed",
                "mutation_submitted": True,
            },
            "twofa_setup": {
                "ok": False,
                "status": "failed",
                "remote_receipt_state": "rejected",
                "mutation_submitted": True,
            },
        }
        with ExitStack() as stack:
            stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
            for name in ("_OPERATION_HANDLERS", "_OPERATION_HANDLER_ALLOWLISTS", "_DISPATCH_HANDLERS"):
                stack.enter_context(patch.dict(getattr(task_gateway, name), {}))
            task_gateway.register_operation_handler(
                "account_setup_retry",
                runtime._handle_native_account_setup,
                source_systems=("webui_runtime",),
                config_allowlist=runtime._RUNTIME_CONFIG_ALLOWLIST,
            )
            stack.enter_context(patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value=outcome))
            queued = task_gateway.submit_durable_operation(
                task_type="account_setup_retry",
                account_id=account_id,
                email="partial-password@example.test",
                source_system="webui_runtime",
                source_id="fixture-password-partial",
                resource_family="openai_interactive",
                data={"steps": ["password", "twofa"]},
                config_snapshot={"password_driver": "protocol", "twofa_driver": "protocol"},
                config_allowlist=tuple(runtime._RUNTIME_CONFIG_ALLOWLIST),
                dispatch=False,
            )
            result = task_gateway._execute_operation_handler("account_setup_retry", int(queued["run_id"]))
            self.settlement_fixture.wait_for_run_released(int(queued["run_id"]))
        self.assertEqual("partial_success", result["database_status"], result)
        persisted = operation_store.get_run(int(queued["run_id"]))
        self.assertTrue(persisted["result_summary"]["password_setup"]["ok"])
        self.assertFalse(persisted["result_summary"]["twofa_setup"]["ok"])
