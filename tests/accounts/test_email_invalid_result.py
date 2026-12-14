"""邮箱失效事实只由明确结果产生，并受当前执行和原邮箱围栏保护。"""
from contextlib import nullcontext
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core import db
from core.operations import task_gateway
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.auth.browser.auth_context import CancellationRequested
from core.storage import postgres, records
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures


EMAIL = "invalid-mailbox@example.test"


def mark(account_id, email, result, **kwargs):
    from core.accounts.email_invalid import mark_invalid_email_result

    return mark_invalid_email_result(account_id, email, result, **kwargs)


class EmailInvalidResultTests(unittest.TestCase):
    def test_only_exact_structured_invalid_evidence_marks(self):
        evidence = (
            {"cause_code": "email_resource_invalid"},
            {"error_code": "email_resource_invalid"},
            {"error": "email_resource_invalid"},
            {"auth_diagnostics": {"operation": "email_otp", "mailbox_error_code": "email_resource_invalid"}},
            {"auth_diagnostics": {"operation": "roxy_email_otp", "cause_operation": "email_otp",
                                  "mailbox_error_code": "email_resource_invalid"}},
            {"diagnostic": {"primary": {"reason_code": "email_resource_invalid"}}},
            {"step_results": {"password": {"cause_code": "email_resource_invalid"}}},
        )
        for fields in evidence:
            with self.subTest(fields=fields), patch.object(db, "set_accounts_email_invalid", return_value={"updated_count": 1}) as write:
                result = {"ok": False, "status": "failed", **fields}
                checkpoint = Mock()
                mark(7, EMAIL, result, checkpoint=checkpoint)
                self.assertEqual("marked", result["email_invalid_marking"]["status"])
                self.assertEqual({7: EMAIL}, write.call_args.kwargs["expected_emails"])
                self.assertEqual([7], write.call_args.args[0])
                self.assertTrue(write.call_args.kwargs["invalid"])
                self.assertNotIn("icloud_account_id", write.call_args.kwargs)
                self.assertGreaterEqual(checkpoint.call_count, 1)

    def test_timeouts_network_auth_and_text_do_not_mark(self):
        for fields in (
            {"cause_code": "email_otp_no_mail"}, {"error_code": "email_resource_expired"},
            {"auth_diagnostics": {"operation": "email_otp", "mailbox_error_code": "inbound_code_timeout"}},
            {"auth_diagnostics": {"operation": "email_otp", "mailbox_error_code": "source_authentication_failed"}},
            {"auth_diagnostics": {"operation": "password_verify", "mailbox_error_code": "email_resource_invalid"}},
            {"error": "邮箱失效 email_resource_invalid"},
            {"message": "email_resource_invalid"}, {"raw": {"error_code": "email_resource_invalid"}},
        ):
            with self.subTest(fields=fields), patch.object(db, "set_accounts_email_invalid") as write:
                result = {"ok": False, **fields}
                original = deepcopy(result)
                mark(7, EMAIL, result)
                self.assertEqual(original, result)
                write.assert_not_called()

    def test_control_failures_propagate_without_storing_a_failure_receipt(self):
        errors = (OperationCancelled, task_gateway.OperationLeaseLost, CancellationRequested,
                  OperationAccountDeactivated, *task_gateway.SETTLEMENT_CONTROL_ERRORS)
        for error_type in errors:
            with self.subTest(error_type=error_type), patch.object(db, "set_accounts_email_invalid", side_effect=error_type("控制退出")):
                result = {"error_code": "email_resource_invalid"}
                with self.assertRaises(error_type):
                    mark(7, EMAIL, result)
                self.assertNotIn("email_invalid_marking", result)

    def test_checkpoint_control_failure_prevents_writes(self):
        with patch.object(db, "set_accounts_email_invalid") as write:
            with self.assertRaises(task_gateway.OperationLeaseLost):
                mark(7, EMAIL, {"error_code": "email_resource_invalid"},
                     checkpoint=Mock(side_effect=task_gateway.OperationLeaseLost("旧执行")))
        write.assert_not_called()

    def test_mark_failure_is_secondary_and_preserves_unknown_business_receipt(self):
        from core.accounts.email_invalid import marking_diagnostic

        result = {"ok": False, "status": "attention_required", "error": "password_reset_otp_failed",
                  "cause_code": "email_resource_invalid", "outcome": "request_unknown",
                  "remote_receipt_state": "unknown", "message": "原任务失败"}
        original = deepcopy(result)
        with patch.object(db, "set_accounts_email_invalid", side_effect=RuntimeError("私有错误原文")):
            mark(7, EMAIL, result)
        self.assertEqual(original, {key: result[key] for key in original})
        self.assertEqual("failed", result["email_invalid_marking"]["status"])
        observation = {"primary": {"reason_code": "email_resource_invalid"},
                       "actions": [{"operation": "email_otp", "submission": "submitted"}]}
        frozen = task_gateway.OperationResult.failed("原任务失败", diagnostic=observation)
        diagnostic = marking_diagnostic(frozen.diagnostic, result)
        diagnostic = task_gateway.OperationResult.failed("原任务失败", diagnostic=diagnostic).as_dict()["diagnostic"]
        self.assertEqual(observation["actions"], diagnostic["actions"])
        self.assertEqual(observation, frozen.as_dict()["diagnostic"])
        self.assertEqual(observation["primary"], diagnostic["primary"])
        self.assertEqual("internal.storage", diagnostic["issues"][0]["reason_code"])
        self.assertNotIn("私有错误原文", str(result) + str(diagnostic))


class EmailInvalidResultStorageTests(PostgresTestCase):
    def setUp(self):
        records.init()
        operation.init()
        self.account_id = record_fixtures.create_account({"email": EMAIL, "account_status": "active", "access_token": "fixture-at"})
        self.pool_id = record_fixtures.create_generic_api_mailbox({"email": EMAIL, "status": "used"})
        self.other_id = record_fixtures.create_generic_api_mailbox({"email": "other@example.test", "status": "available"})
        self.binding_id = record_fixtures.create_email_address_allocation({
            "source": "generic_api", "parent_id": self.pool_id, "address": EMAIL, "address_norm": EMAIL,
            "parent_kind": "generic_api", "parent_address": EMAIL, "inbox_profile_id": 0,
            "strategy": "original", "tag": "", "state": "used", "account_id": self.account_id,
        })

    def context(self):
        task = operation.create_runtime_task(task_type="password_reset_required", account_id=self.account_id, email=EMAIL, trigger="fixture")
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id="current-worker", worker_pid=1)
        token = operation.acquire_account_lease(account_id=self.account_id, run_id=run_id)
        return SimpleNamespace(checkpoint=Mock(), storage_scope=nullcontext,
            execution_fence={"run_id": run_id, "execution_id": "current-worker", "lease_token": token})

    def test_confirmed_invalid_fact_marks_account_pool_and_exact_address(self):
        result = {"status": "attention_required", "cause_code": "email_resource_invalid", "outcome": "request_unknown"}
        mark(self.account_id, EMAIL, result, operation_context=self.context())
        self.assertEqual("marked", result["email_invalid_marking"]["status"])
        for spec, row_id in ((records.ACCOUNTS, self.account_id), (records.GENERIC_API_POOL, self.pool_id),
                             (records.EMAIL_ADDRESS_ALLOCATIONS, self.binding_id)):
            self.assertIs(records.get_row(spec, row_id)["email_invalid"], True)
        self.assertFalse(record_fixtures.snapshot_generic_api_mailbox(self.other_id).get("email_invalid", False))
        account = record_fixtures.snapshot_account(self.account_id)
        self.assertEqual(("active", "fixture-at"), (account["account_status"], account["access_token"]))
        self.assertEqual("request_unknown", result["outcome"])

    def test_old_mailbox_result_does_not_mark_rebound_account_or_pool(self):
        context = self.context()
        record_fixtures.update_account(self.account_id, {"email": "rebound@example.test"})
        result = {"error_code": "email_resource_invalid"}
        mark(self.account_id, EMAIL, result, operation_context=context)
        self.assertEqual("skipped", result["email_invalid_marking"]["status"])
        self.assertFalse(record_fixtures.snapshot_account(self.account_id)["email_invalid"])
        self.assertFalse(record_fixtures.snapshot_generic_api_mailbox(self.pool_id).get("email_invalid", False))

    def test_owner_change_after_checkpoint_cannot_mark_any_resource(self):
        context = self.context()

        def replaced():
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"UPDATE {operation._table('operation_runs')} SET execution_id=%s WHERE id=%s",
                            ("replacement-worker", context.execution_fence["run_id"]))

        context.checkpoint.side_effect = replaced
        with self.assertRaises(task_gateway.OperationLeaseLost):
            mark(self.account_id, EMAIL, {"error_code": "email_resource_invalid"}, operation_context=context)
        self.assertFalse(record_fixtures.snapshot_account(self.account_id)["email_invalid"])
        self.assertFalse(record_fixtures.snapshot_generic_api_mailbox(self.pool_id).get("email_invalid", False))

    def test_wrong_lease_token_cannot_write(self):
        context = self.context()
        context.execution_fence["lease_token"] = "expired-fixture-token"
        with self.assertRaises(task_gateway.OperationLeaseLost):
            mark(self.account_id, EMAIL, {"error_code": "email_resource_invalid"}, operation_context=context)
        self.assertFalse(record_fixtures.snapshot_account(self.account_id)["email_invalid"])

    def test_expired_lease_cannot_write(self):
        context = self.context()
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(f"UPDATE {operation._table('account_operation_leases')} SET expires_at=now()-interval '1 second' WHERE run_id=%s",
                        (context.execution_fence["run_id"],))
        with self.assertRaises(task_gateway.OperationLeaseLost):
            mark(self.account_id, EMAIL, {"error_code": "email_resource_invalid"}, operation_context=context)
        self.assertFalse(record_fixtures.snapshot_account(self.account_id)["email_invalid"])

    def test_another_accounts_execution_cannot_mark_target(self):
        context = self.context()
        other_email = "other-account@example.test"
        other_id = record_fixtures.create_account({"email": other_email, "account_status": "active"})
        with self.assertRaises(task_gateway.OperationLeaseLost):
            mark(other_id, other_email, {"error_code": "email_resource_invalid"}, operation_context=context)
        self.assertFalse(record_fixtures.snapshot_account(other_id)["email_invalid"])
