"""换绑执行与受控事务集成，所有外部服务都用替身。"""
from unittest.mock import patch

import pytest

from core.accounts.email_change import execution, followup, mailbox, service
from core.operations import task_gateway
from core.storage import accounts
from core.storage.accounts import device_profiles, protocol_sessions
from core.storage.operations import store as operation
from tests.accounts import test_email_change_reporting as reporting
from tests.accounts.test_email_change_commit_guard import EmailChangeGuardCase
from tests.storage_support import record_fixtures as records


def scenario():
    return reporting.EmailChangeReportingTests().scenario()


def test_no_execution_owner_never_falls_back_to_unfenced_writes():
    with scenario() as case:
        case.context.execution_fence = {}
        with pytest.raises(task_gateway.OperationLeaseLost):
            service._handle_email_change(case.context)
        case.db.claim_account_email_change.assert_not_called()
        case.db.finish_account_email_change.assert_not_called()
        case.provider.acquire_email.assert_not_called()


@pytest.mark.parametrize("saved", [True, False])
def test_failed_preparation_stops_before_network_and_returns_only_owned_inventory(saved):
    with scenario() as case:
        case.db.mark_account_email_change_running.return_value = False
        case.db.finish_account_email_change.return_value = saved
        result = service._handle_email_change(case.context)
        assert result.status == ("failed" if saved else "request_unknown")
        case.proxy.assert_not_called()
        case.begin.assert_not_called()
        assert case.release.call_count == int(saved)


def test_stale_owner_cannot_release_or_retry_failure_write():
    with scenario() as case:
        case.db.mark_account_email_change_running.side_effect = PermissionError("expired")
        with pytest.raises(PermissionError):
            service._handle_email_change(case.context)
        case.db.finish_account_email_change.assert_not_called()
        case.release.assert_not_called()
        case.proxy.assert_not_called()


def test_rejected_request_cannot_release_on_failed_writeback():
    with scenario() as case:
        case.protocol.verify.side_effect = service.RemoteRequestRejected("rejected", http_status=400)
        case.db.finish_account_email_change.return_value = False
        result = service._handle_email_change(case.context)
        assert result.status == "request_unknown"
        case.release.assert_not_called()
        case.db.finish_account_email_change.assert_called_once()


@pytest.mark.parametrize("same", [True, False])
def test_failed_recording_of_duplicate_target_never_returns_it_to_inventory(same):
    with scenario() as case:
        if same:
            case.provider.acquire_email.return_value = case.context.email
        else:
            case.db.get_account_by_email.return_value = {"id": 31}
        case.db.finish_account_email_change.side_effect = [RuntimeError("temporary"), True]
        assert service._handle_email_change(case.context).status == "failed"
        case.release.assert_not_called()
        case.proxy.assert_not_called()


def test_receipt_and_cleanup_errors_do_not_expose_mailbox_or_exception(caplog):
    secret = "private-inventory-detail"
    with scenario() as case, patch.object(
        followup, "_enqueue_live_check_child", side_effect=RuntimeError(secret),
    ):
        result = service._handle_email_change(case.context)
        assert result.status == "success"
        assert "new_email" not in result.summary
        assert "new@example.test" not in str(result.summary)
        assert secret not in str(result.summary)
    with patch.object(mailbox.email_provider, "release_email", side_effect=RuntimeError(secret)):
        status = mailbox._finalize_consumed_email("new@example.test", 7, "outlook")
    assert status["status"] == "failed"
    assert "new@example.test" not in caplog.text
    assert secret not in caplog.text


class ExecutionGuardStorageTests(EmailChangeGuardCase):
    def test_worker_uses_one_lease_and_request_for_the_whole_transaction(self):
        readback = execution._safe_readback
        fence = self.owner(self.first)["execution_fence"]
        run = operation.get_run(fence["run_id"])
        with scenario() as case:
            context = case.context
            context.run_id, context.task_id = run["id"], run["task_id"]
            context.account_id, context.email, context.execution_fence = self.account_id, self.first, fence
            case.db.get_account.return_value["email"] = self.first
            case.provider.acquire_email.return_value = self.second
            context.remote_request_started.side_effect = lambda action, **kw: operation.record_remote_intent(
                **fence, action=action, **kw,
            )
            context.remote_request_receipt.side_effect = lambda **kw: operation.record_remote_receipt(**fence, **kw)
            case.begin.side_effect = case.real_begin
            case.db.claim_account_email_change.side_effect = accounts.claim_account_email_change
            case.db.mark_account_email_change_running.side_effect = accounts.mark_account_email_change_running
            case.db.finish_account_email_change.side_effect = accounts.finish_account_email_change

            def read_real_account(*args):
                with patch.object(execution, "db", accounts):
                    return readback(*args)

            case.readback.side_effect = read_real_account
            result = service._handle_email_change(context)
            self.assertEqual(result.status, "success")
            expected = context.remote_request_started.call_args.kwargs["request_id"]
            for call in (case.db.claim_account_email_change, case.db.mark_account_email_change_running,
                         case.db.finish_account_email_change):
                call.assert_called_once()
                self.assertEqual(call.call_args.kwargs["verify_request_id"], expected)
                self.assertEqual(call.call_args.kwargs["execution_fence"], fence)
            case.release.assert_not_called()
            self.assertNotIn(self.second, str(case.events))
        row = records.snapshot_account(self.account_id)
        self.assertEqual(row["email"], self.second)
        self.assertEqual(row["email_binding_version"], 1)
        self.assertEqual(operation.get_run(run["id"])["data"]["email_change_binding"]["committed_version"], 1)
        self.assertIsNone(device_profiles.load_profile(self.account_id, self.first))
        self.assertEqual(device_profiles.load_profile(self.account_id, self.second)["device_id"], "existing")
        self.assertIsNone(protocol_sessions.load_session(self.account_id, self.first))
