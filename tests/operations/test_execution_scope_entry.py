"""执行入口复用首次心跳核验，嵌套入口保留独立只读核验。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import permit_lifecycle, settlement
from core.operations.concurrency_policy import ConcurrencyPolicyError
from core.operations.execution_context import ExecutionContext
from core.storage.operations import permits


@pytest.fixture
def scope_entry(monkeypatch):
    context = ExecutionContext("permit", "execution", "operation_run:7", "plan_check", {"id": 7},
        domain_schema="offline", _domain_url="offline")
    validate = Mock(return_value=True)
    heartbeat = Mock(return_value=True)
    register = Mock()
    threads = []

    class ScopeThread:
        ident = None

        def __init__(self, *, target, name, daemon):
            self.target, self.name, self.daemon = target, name, daemon
            self.started = False
            threads.append(self)

        def start(self):
            self.started = True
            self.ident = 1

        def is_alive(self):
            return False

        def join(self, *, timeout):
            assert timeout == 0.0

    token = permit_lifecycle._CURRENT.set(None)
    monkeypatch.setattr(permit_lifecycle, "_PERMIT_RENEWALS", {})
    monkeypatch.setattr(permits, "validate", validate)
    monkeypatch.setattr(permits, "heartbeat", heartbeat)
    monkeypatch.setattr(permits.postgres, "connect", Mock(side_effect=AssertionError("离线测试禁止连接数据库")))
    monkeypatch.setattr(permit_lifecycle.threading, "Thread", ScopeThread)
    monkeypatch.setattr(settlement, "register_cleanup", register)
    try:
        yield SimpleNamespace(context=context, validate=validate, heartbeat=heartbeat, register=register, threads=threads)
    finally:
        assert not permit_lifecycle._PERMIT_RENEWALS
        permit_lifecycle._CURRENT.reset(token)


@pytest.mark.parametrize("participating", [False, True])
def test_outer_scope_uses_one_exact_heartbeat_and_keeps_renewal_registration(scope_entry, participating):
    case = scope_entry
    context = case.context
    if participating:
        context.settlement_ticket = {"permit_id": context.permit_id, "execution_id": context.execution_id}
    with permit_lifecycle.execution_scope(context) as actual:
        assert actual is context
        assert permit_lifecycle.current_execution() is context
        renewal = context._permit_renewal
        assert permit_lifecycle._PERMIT_RENEWALS[renewal.identity] is renewal
        assert renewal.thread.started and renewal.participating is participating
        case.heartbeat.assert_called_once_with("permit", "execution", state="executing",
            thread_id=permit_lifecycle.threading.get_ident(), schema="offline", database_url=context._domain_url)
        case.validate.assert_not_called()
        if participating:
            case.register.assert_called_once_with(context, renewal, key="permit_heartbeat:permit", blocking=True)
        else:
            case.register.assert_not_called()
    assert permit_lifecycle.current_execution() is None
    assert renewal.stop.is_set() and renewal.release_confirmed
    assert not context.released


def test_nested_scope_validates_without_restarting_or_rewriting_heartbeat(scope_entry):
    case = scope_entry
    with permit_lifecycle.execution_scope(case.context):
        renewal = case.context._permit_renewal
        with permit_lifecycle.execution_scope(case.context) as nested:
            assert nested is case.context
            assert nested._permit_renewal is renewal
        assert permit_lifecycle.current_execution() is case.context
        case.validate.assert_called_once_with("permit", "execution", schema="offline",
            database_url=case.context._domain_url)
        assert case.heartbeat.call_count == len(case.threads) == 1


@pytest.mark.parametrize("outcome", [False, OSError("嵌套许可读取暂不可用")])
def test_nested_validation_failure_preserves_original_scope_and_error(scope_entry, outcome):
    case = scope_entry
    with permit_lifecycle.execution_scope(case.context):
        renewal = case.context._permit_renewal
        if isinstance(outcome, Exception):
            case.validate.side_effect = outcome
        else:
            case.validate.return_value = outcome
        with pytest.raises(type(outcome) if isinstance(outcome, Exception) else ConcurrencyPolicyError) as raised:
            with permit_lifecycle.execution_scope(case.context):
                pytest.fail("无效嵌套许可不能进入业务")
        if isinstance(outcome, Exception):
            assert raised.value is outcome
        else:
            assert raised.value.code == "permit_owner_lost"
        assert permit_lifecycle.current_execution() is case.context
        assert not renewal.stop.is_set()
        assert case.heartbeat.call_count == len(case.threads) == 1


def test_nested_foreign_permit_is_rejected_without_heartbeat(scope_entry):
    case = scope_entry
    foreign = ExecutionContext("other", "generation", "operation_run:8", "plan_check", {"id": 8},
        domain_schema="offline", _domain_url="offline")
    with permit_lifecycle.execution_scope(case.context):
        with pytest.raises(ConcurrencyPolicyError) as raised:
            with permit_lifecycle.execution_scope(foreign):
                pytest.fail("不能在当前许可下进入另一许可")
        assert raised.value.code == "concurrency_policy_invalid"
        case.validate.assert_called_once_with("other", "generation", schema="offline", database_url=foreign._domain_url)
        assert permit_lifecycle.current_execution() is case.context
        assert case.heartbeat.call_count == len(case.threads) == 1


@pytest.mark.parametrize("outcome", [False, OSError("首次心跳提交应答未知")])
def test_outer_heartbeat_failure_never_starts_callback_or_renewal(scope_entry, outcome):
    case = scope_entry
    if isinstance(outcome, Exception):
        case.heartbeat.side_effect = outcome
    else:
        case.heartbeat.return_value = outcome
    with pytest.raises(type(outcome) if isinstance(outcome, Exception) else ConcurrencyPolicyError) as raised:
        with permit_lifecycle.execution_scope(case.context):
            pytest.fail("未确认首次心跳不能进入业务")
    if isinstance(outcome, Exception):
        assert raised.value is outcome
    else:
        assert raised.value.code == "permit_owner_lost"
    assert permit_lifecycle.current_execution() is None
    assert not case.context.released and not case.context._stop.is_set()
    assert not case.threads and not hasattr(case.context, "_permit_renewal")
    case.validate.assert_not_called()
    case.register.assert_not_called()


def test_released_context_is_rejected_before_database_and_renewal(scope_entry):
    case = scope_entry
    case.context.released = True
    with pytest.raises(ConcurrencyPolicyError) as raised:
        with permit_lifecycle.execution_scope(case.context):
            pytest.fail("本地已释放许可不能再次执行")
    assert raised.value.code == "permit_owner_lost"
    assert permit_lifecycle.current_execution() is None
    assert not case.threads
    case.validate.assert_not_called()
    case.heartbeat.assert_not_called()
    case.register.assert_not_called()
