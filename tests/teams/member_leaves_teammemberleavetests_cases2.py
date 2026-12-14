"""按场景拆分的回归用例；由原测试类组合并收集。"""
from __future__ import annotations
from contextlib import nullcontext
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask
import pytest
from core.auth.state_machine import CancellationRequested
from core.operations import task_gateway
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.storage.operations import store as operations
from core.teams import execution_common, member_leave, service
from core.teams.errors import TeamError
from core.teams.validation import validate_payload
from tests.support_pg import PostgresTestCase
from tests.teams import test_execution as execution_fixture
from tests.storage_support import team_registration_records
from tests.storage_support import member_leaves_dbfacts1
from tests.teams.member_leaves_remote_fixture import _LeaveRemote


class TeamMemberLeaveTestsCases2:
    def test_before_leave_auth_cancellation_becomes_runtime_cancel_without_delete_or_unknown_receipt(self):
        signal = CancellationRequested("认证安全检查点收到退出任务取消请求")
        context, data, remote, delete_calls, receipts, intent_attempts = self.before_leave_control_fixture(signal)
        with patch.object(execution_common, "remote_adapter", return_value=remote):
            with self.assertRaises(OperationCancelled) as caught:
                member_leave._execute_member(context, data)
        self.assertEqual(str(signal), str(caught.exception))
        self.assertEqual(["team_member_leave"], intent_attempts)
        self.assertEqual([], delete_calls)
        self.assertEqual([], receipts)


    def test_confirmed_leave_keeps_remote_fact_when_receipt_save_is_interrupted(self):
        context, data, _, _, _, _ = self.before_leave_control_fixture(None)
        context.remote_request_started = lambda *_args, **_kwargs: None
        for signal in (
            OperationAccountDeactivated("退出已确认后账号被停用"),
            OperationCancelled("退出已确认后任务收到取消"),
            CancellationRequested("退出已确认后认证收到取消"),
        ):
            with self.subTest(signal=type(signal).__name__):
                remote = _LeaveRemote()
                with patch.object(execution_common, "remote_adapter", return_value=remote), patch.object(
                    member_leave, "_save_receipt", side_effect=signal,
                ):
                    result = member_leave._execute_member(context, data)
                self.assertEqual("request_unknown", result.status)
                self.assertTrue(result.summary["remote_left"])
                self.assertFalse(result.summary["local_binding_released"])
                self.assertEqual([self.accounts[1]], remote.calls)
