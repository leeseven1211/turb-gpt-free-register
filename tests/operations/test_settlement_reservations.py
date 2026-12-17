"""有界结算预留的逐项消费、嵌套、失败和并发容量回归。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event

import pytest

from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementPending
from tests.operations.settlement_coordinator_support import execution, registry


def register(name):
    context = execution(name)
    ticket = {"permit_id": context.permit_id, "execution_id": context.execution_id}
    return context, ticket, settlement.register_execution(context, ticket)


@pytest.mark.parametrize("count", [0, -1, 9, True, 1.5, None])
def test_invalid_counts_never_change_reservations(registry, count):
    with pytest.raises(ValueError), settlement.reserve_admissions(count):
        raise AssertionError("无效数量不应进入预留区")
    assert settlement._RESERVATIONS == 0
    assert settlement._RESERVATION.get() is None


def test_partial_consumption_and_duplicate_original_return_unused_capacity(registry):
    with settlement.reserve_admissions(8) as granted:
        assert granted
        assert settlement._RESERVATIONS == 8
        contexts = [register(str(index)) for index in (7, 0, 4)]
        assert settlement._RESERVATIONS == 5
        context, ticket, prior = contexts[1]
        assert settlement.register_execution(context, ticket) is prior
        assert settlement._RESERVATIONS == 5
        with pytest.raises(OperationSettlementConflict):
            settlement.register_execution(context, {**ticket, "ticket_id": "foreign"})
        assert settlement._RESERVATIONS == 5
    assert settlement._RESERVATIONS == 0
    assert len(settlement._EXPECTED) == 3


def test_nested_success_and_exception_restore_only_the_outer_credit(registry):
    with settlement.reserve_admissions(2) as outer:
        assert outer
        original = settlement._RESERVATION.get()
        with pytest.raises(RuntimeError), settlement.reserve_admissions(3) as inner:
            assert inner
            register("nested-first")
            register("nested-second")
            assert settlement._RESERVATIONS == 3
            raise RuntimeError("合成提交前失败")
        assert settlement._RESERVATION.get() is original
        assert settlement._RESERVATIONS == 2
        register("outer-first")
        register("outer-second")
        assert settlement._RESERVATIONS == 0
    assert settlement._RESERVATION.get() is None
    assert len(settlement._EXPECTED) == 4


def test_denied_nested_scope_cannot_consume_outer_credit(registry, monkeypatch):
    monkeypatch.setattr(settlement, "_MAX_RESPONSIBILITIES", 2)
    with settlement.reserve_admissions(2) as granted:
        assert granted
        original = settlement._RESERVATION.get()
        with settlement.reserve_admission() as denied:
            assert not denied
            assert settlement._RESERVATION.get() is None
            with pytest.raises(OperationSettlementPending):
                register("denied-inner")
        assert settlement._RESERVATION.get() is original
        register("outer-restored")
        assert settlement._RESERVATIONS == 1
    assert settlement._RESERVATIONS == 0


def test_uncommitted_failure_releases_all_preallocated_slots(registry):
    with pytest.raises(RuntimeError), settlement.reserve_admissions(8) as granted:
        assert granted
        raise RuntimeError("合成事务回滚")
    assert settlement._RESERVATIONS == 0
    assert not settlement._EXPECTED
    assert settlement._RESERVATION.get() is None


def test_two_threads_cannot_both_reserve_the_last_eight_slots(registry, monkeypatch):
    monkeypatch.setattr(settlement, "_MAX_RESPONSIBILITIES", 8)
    start, both_entered, leave = Barrier(2), Barrier(2), Event()

    def reserve():
        start.wait(timeout=1)
        with settlement.reserve_admissions(8) as granted:
            both_entered.wait(timeout=1)
            if granted:
                assert leave.wait(2)
            return granted

    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(reserve) for _ in range(2)]
        try:
            while not any(future.done() for future in futures):
                leave.wait(.002)
            assert settlement._RESERVATIONS == 8
        finally:
            leave.set()
        assert sorted(future.result(timeout=2) for future in futures) == [False, True]
    assert settlement._RESERVATIONS == 0


def test_other_context_cannot_steal_reserved_credit_and_fresh_items_consume_one(registry, monkeypatch):
    monkeypatch.setattr(settlement, "_MAX_RESPONSIBILITIES", 8)
    with settlement.reserve_admissions(8) as granted:
        assert granted
        assert settlement._claim_healthy()
        with ThreadPoolExecutor(1) as pool:
            outsider = pool.submit(register, "foreign-thread")
            with pytest.raises(OperationSettlementPending):
                outsider.result(timeout=1)
        for index in range(8):
            register(f"reserved-{index}")
            assert settlement._RESERVATIONS == 7 - index
        assert not settlement._claim_healthy()
    assert len(settlement._EXPECTED) == 8


def test_owner_loss_after_reservation_retains_committed_registration(registry, monkeypatch):
    with settlement.reserve_admissions(2) as granted:
        assert granted
        monkeypatch.setattr(settlement, "_owner_blocks_claiming", lambda: True)
        context, _, item = register("committed-before-owner-loss")
        assert settlement.responsibility(context) is item
        assert settlement._RESERVATIONS == 1
        assert not settlement._claim_healthy()
        with settlement.reserve_admission() as denied:
            assert not denied
    assert settlement._RESERVATIONS == 0
    assert len(settlement._EXPECTED) == 1
