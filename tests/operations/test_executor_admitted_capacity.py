"""已提交许可携带当前准入容量，执行器不逐项重读完整配置。"""
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import settlement
from core.operations.execution_context import ExecutionContext
from core.operations.executor import AccountOperationExecutor, ScopedClaimWork
from tests.operations.settlement_coordinator_support import registry


def registered(index, *, limit=8, revision=1):
    ticket = {"permit_id": f"permit-{index}", "execution_id": f"execution-{index}",
              "execution_key": f"operation_run:{index}"}
    context = ExecutionContext(ticket["permit_id"], ticket["execution_id"], ticket["execution_key"],
                               "plan_check", {"id": index}, revision, domain_schema="test_capacity",
                               _domain_url="postgresql://capacity.invalid/not-contacted",
                               settlement_ticket=ticket,
                               admission_scopes=({"kind": "global", "key": "deployment", "limit": limit},))
    settlement.register_execution(context, ticket)
    return context


@pytest.fixture
def admission(monkeypatch, registry):
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda *args: True)
    monkeypatch.setattr("core.runtime.execution_access.execution_allowed", lambda: True)
    monkeypatch.setattr("core.runtime.execution_access.require_execution_component", lambda: None)


def test_eight_committed_submissions_only_read_policy_when_carrier_is_created(admission):
    provider = Mock(return_value=8)
    pool, release = AccountOperationExecutor(provider), Event()
    contexts = [registered(index) for index in range(8)]
    try:
        work = [ScopedClaimWork.for_execution(lambda: release.wait(3), context) for context in contexts]
        futures = [pool.try_submit(callback) for callback in work]
        assert all(future is not None for future in futures)
        assert pool.runtime_status()["accepted"] == 8
        provider.assert_called_once()
    finally:
        release.set()
        pool.shutdown()


def test_generic_scoped_and_unscoped_work_still_read_live_provider(admission):
    provider = Mock(return_value=8)
    pool = AccountOperationExecutor(provider)
    try:
        assert pool.try_submit(ScopedClaimWork(int), "7").result(timeout=2) == 7
        assert pool.try_submit(int, "8").result(timeout=2) == 8
        assert provider.call_count == 2
    finally:
        pool.shutdown()


def test_unregistered_or_started_ticket_cannot_supply_carrier_capacity(admission):
    context = registered(1)
    settlement.callback_started(context)
    with pytest.raises(ValueError):
        ScopedClaimWork.for_execution(int, context)
    missing = SimpleNamespace(**vars(context))
    with pytest.raises(ValueError):
        ScopedClaimWork.for_execution(int, missing)


def test_old_ticket_cannot_raise_shared_budget_after_new_live_limit_is_observed(admission):
    provider = Mock(return_value=8)
    pool, release = AccountOperationExecutor(provider), Event()
    old = registered(1, limit=8, revision=1)
    try:
        assert pool.try_submit(ScopedClaimWork.for_execution(lambda: release.wait(3), old)) is not None
        provider.return_value = 1
        assert pool.available_slots() == 0
        assert pool.try_submit(ScopedClaimWork.for_execution(int, registered(2, limit=8, revision=1)), "7") is None
        assert pool.runtime_status()["accepted"] == 1
        assert pool._budget_limit == 1
    finally:
        release.set()
        pool.shutdown()


def test_reused_admitted_carrier_still_checks_current_accepted_hard_limit(admission):
    pool, release = AccountOperationExecutor(lambda: 1), Event()
    try:
        first = pool.try_submit(ScopedClaimWork.for_execution(lambda: release.wait(3), registered(1, limit=1)))
        assert first is not None
        assert pool.try_submit(ScopedClaimWork.for_execution(int, registered(2, limit=1)), "7") is None
        assert pool.runtime_status()["accepted"] == 1
    finally:
        release.set()
        pool.shutdown()


def test_matching_existing_carrier_needs_no_policy_read(admission):
    provider = Mock(return_value=8)
    pool = AccountOperationExecutor(provider)
    try:
        assert pool.try_submit(int, "1").result(timeout=2) == 1
        provider.reset_mock()
        assert pool.try_submit(ScopedClaimWork.for_execution(int, registered(1)), "7").result(timeout=2) == 7
        provider.assert_not_called()
    finally:
        pool.shutdown()


@pytest.mark.parametrize("change", ["lower", "closed"])
def test_current_budget_and_close_are_rechecked_after_pool_reuse(admission, monkeypatch, change):
    pool = AccountOperationExecutor(lambda: 8)
    original = pool._current_executor
    try:
        assert pool.try_submit(int, "1").result(timeout=2) == 1
        def racing_current(**kwargs):
            executor = original(**kwargs)
            with pool._condition:
                if change == "closed":
                    pool._runtime_closed = True
                else:
                    pool._budget_limit = 1
                    pool._accepted = 1
            return executor
        monkeypatch.setattr(pool, "_current_executor", racing_current)
        work = ScopedClaimWork.for_execution(int, registered(1))
        if change == "closed":
            with pytest.raises(RuntimeError, match="runtime_executor_closed"):
                pool.try_submit(work, "7")
            assert pool.runtime_status()["accepted"] == 0
        else:
            assert pool.try_submit(work, "7") is None
            assert pool.runtime_status()["accepted"] == 1
    finally:
        with pool._condition:
            pool._accepted = 0
        pool.shutdown()


@pytest.mark.parametrize("scope", [
    {"kind": "global", "key": "other", "limit": 8},
    {"kind": "global", "key": "deployment", "limit": True},
    {"kind": "global", "key": "deployment", "limit": 0},
    {"kind": "global", "key": "deployment", "limit": 8, "units": 2},
])
def test_invalid_global_scope_never_becomes_carrier_capacity(admission, scope):
    execution = registered(1)
    execution.admission_scopes = (scope,)
    with pytest.raises(ValueError):
        ScopedClaimWork.for_execution(int, execution)


def test_scoped_gate_closure_rejects_admitted_work_without_provider_read(admission, monkeypatch):
    provider = Mock(return_value=8)
    pool = AccountOperationExecutor(provider)
    try:
        work = ScopedClaimWork.for_execution(int, registered(1))
        monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: False)
        assert pool.try_submit(work, "7") is None
        provider.assert_not_called()
    finally:
        pool.shutdown()


def test_generic_callable_with_same_named_capacity_attribute_still_reads_live_provider(admission):
    provider = Mock(return_value=8)
    pool = AccountOperationExecutor(provider)
    try:
        assert pool.try_submit(int, "1").result(timeout=2) == 1
        provider.reset_mock()
        def ordinary(value):
            return int(value)
        ordinary.admitted_capacity = ScopedClaimWork.for_execution(int, registered(1)).admitted_capacity
        assert pool.try_submit(ordinary, "7").result(timeout=2) == 7
        provider.assert_called_once()
    finally:
        pool.shutdown()
