"""归还集合的线程、期限、结果与运行代责任；仓储边界均为离线替身。"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields
from threading import Barrier, Event, Lock
from time import monotonic, sleep

import pytest

from core.operations import permit_handoff_batch, settlement
from core.operations.settlement_contracts import SettlementDomain


@pytest.fixture
def batch(monkeypatch):
    from core.storage import postgres
    def forbidden(*args, **kwargs):
        raise AssertionError("归还队列用例禁止真实数据库访问")
    monkeypatch.setattr(postgres, "connect", forbidden)
    monkeypatch.setattr(settlement, "_HANDOFF_BATCH_STATE", permit_handoff_batch._new_state(), raising=False)
    return permit_handoff_batch


def request(batch, index, *, domain=None, deadline=None):
    domain = domain or SettlementDomain("postgresql://queue.invalid/not-contacted", "test_queue", "test_queue", "domain")
    return batch.NativeHandoffRequest(domain=domain,
        ticket={"permit_id": f"permit-{index}", "execution_id": f"execution-{index}", "ticket_id": f"ticket-{index}",
                "domain_id": domain.domain_id, "operation_schema": domain.operation_schema,
                "permit_schema": domain.permit_schema},
        receipt_fingerprint={"receipt_id": index + 1, "receipt_uuid": f"receipt-{index}",
            "transition_id": f"transition-{index}", "request_digest": "request", "actual_digest": "actual"},
        reason="原执行归还", deadline=deadline or monotonic() + 2, request_id=f"request-{index}")


def wait_until(predicate):
    deadline = monotonic() + 1
    while not predicate() and monotonic() < deadline:
        sleep(.001)
    assert predicate()


def rows_for(requests, state="released"):
    return tuple({"request_id": row.request_id, "permit_id": row.ticket["permit_id"],
                  "execution_id": row.ticket["execution_id"], "state": state} for row in requests)


def repository(monkeypatch, method):
    from core.storage.operations import permits
    monkeypatch.setattr(permits, "release_handoffs", method, raising=False)


def test_finite_request_is_immutable_and_has_no_executable_or_context_field(batch):
    value = request(batch, 1)
    assert {field.name for field in fields(value)} == {
        "domain", "ticket", "receipt_fingerprint", "reason", "deadline", "request_id"}
    assert batch._COALESCE_SECONDS == .002
    with pytest.raises(TypeError):
        value.ticket["permit_id"] = "other"
    with pytest.raises(TypeError):
        batch._submit(object())


@pytest.mark.parametrize("signal", [KeyboardInterrupt, SystemExit])
def test_fatal_after_first_enqueue_notification_cannot_leave_an_orphan(batch, monkeypatch, signal):
    state, calls = batch._capture_state(), []
    original, notified = state.condition.notify_all, False
    def notify():
        nonlocal notified
        original()
        if not notified:
            notified = True
            raise signal()
    monkeypatch.setattr(state.condition, "notify_all", notify)
    monkeypatch.setattr("core.storage.operations.permits.release", lambda *args, **kwargs: calls.append(args) or True)
    with pytest.raises(signal):
        batch._submit(request(batch, 1))
    assert not any(batch._runtime_counts().values())
    assert batch._submit(request(batch, 2)).state == "released"
    assert calls == [("permit-2", "execution-2")]


def test_singleton_uses_original_explicit_scalar_boundary(batch, monkeypatch):
    calls = []
    def release(permit_id, execution_id, **kwargs):
        calls.append((permit_id, execution_id, kwargs))
        return True
    monkeypatch.setattr("core.storage.operations.permits.release", release)
    value = request(batch, 1)
    result = batch._submit(value)
    assert result.state == "released" and result.request_id == value.request_id
    assert calls[0][:2] == ("permit-1", "execution-1")
    assert calls[0][2]["handoff_ticket"] == value.ticket
    assert calls[0][2]["deadline"] == value.deadline
    assert batch._runtime_counts() == {"queued": 0, "selected": 0, "active_groups": 0, "unconsumed": 0, "unverified": 0}


def test_domain_fifo_selection_has_two_active_group_limit(batch, monkeypatch):
    monkeypatch.setattr(batch, "_MAX_GROUP_SIZE", 2)
    values = [request(batch, index) for index in range(8)]
    lane = batch._Lane()
    lane.queued.extend(batch._Slot(value, entered=0) for value in values)
    with batch._capture_state().condition:
        batch._capture_state().lanes[values[0].domain] = lane
        first = batch._choose(batch._capture_state(), values[0].domain, lane, monotonic())
        second = batch._choose(batch._capture_state(), values[0].domain, lane, monotonic())
        assert batch._choose(batch._capture_state(), values[0].domain, lane, monotonic()) is None
    assert [slot.request for slot in first[1]] == values[:2]
    assert [slot.request for slot in second[1]] == values[2:4]
    assert [slot.request for slot in lane.queued] == values[4:]
    assert batch._runtime_counts() == {"queued": 4, "selected": 4, "active_groups": 2, "unconsumed": 0, "unverified": 0}


def test_eight_original_callers_only_consume_their_own_aligned_result(batch, monkeypatch):
    entered, guard, calls = Barrier(8), Lock(), []
    def many(values, *, domain, deadline):
        with guard:
            calls.append(tuple(row["request_id"] for row in values))
        return tuple({"request_id": row["request_id"], "permit_id": row["ticket"]["permit_id"],
                      "execution_id": row["ticket"]["execution_id"], "state": "released"} for row in values)
    repository(monkeypatch, many)
    monkeypatch.setattr("core.storage.operations.permits.release", lambda *args, **kwargs: True)
    def own(value):
        # 实际接线还应在这里持自己的 context 锁；leader 只有 value，拿不到该锁。
        with Lock():
            entered.wait()
            return batch._submit(value)
    values = [request(batch, index) for index in range(8)]
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(own, value) for value in values]
        results = [future.result(timeout=2) for future in futures]
    assert [result.request_id for result in results] == [value.request_id for value in values]
    assert all(result.state == "released" for result in results)
    assert all(2 <= len(group) <= 8 for group in calls)
    assert any(len(group) >= 2 for group in calls)
    assert not any(batch._runtime_counts().values())


def test_selected_io_waiters_do_not_return_at_deadline_or_shutdown(batch, monkeypatch):
    arrived, allow_exit, entered = Barrier(8), Event(), Event()
    selected, guard = set(), Lock()
    def perform(values, deadline):
        members = values if isinstance(values, tuple) else (values,)
        with guard:
            selected.update(row.request_id for row in members)
        entered.set()
        assert allow_exit.wait(2)
        return tuple(batch._outcome(row, "released") for row in members)
    monkeypatch.setattr(batch, "_release_one", perform)
    monkeypatch.setattr(batch, "_release_many", perform)
    values = [request(batch, index, deadline=monotonic() + .15) for index in range(8)]
    def own(value):
        arrived.wait()
        return batch._submit(value)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {value.request_id: pool.submit(own, value) for value in values}
        try:
            assert entered.wait(1)
            batch._begin_shutdown(monotonic())
            sleep(.16)
            with guard:
                active = tuple(selected)
            assert active and all(not futures[key].done() for key in active)
            assert not batch._reset_idle_runtime()
        finally:
            allow_exit.set()
        results = [future.result(timeout=1) for future in futures.values()]
    assert all(row.state in {"released", "not_started"} for row in results)
    assert not any(batch._runtime_counts().values())
    assert batch._reset_idle_runtime()


@pytest.mark.parametrize("signal", [KeyboardInterrupt, SystemExit])
@pytest.mark.parametrize("phase", ["before_io", "during_io"])
def test_fatal_leader_publishes_unknown_to_all_selected_before_reraising(batch, monkeypatch, signal, phase):
    arrived = Barrier(8)
    def fatal(*args, **kwargs):
        raise signal()
    if phase == "before_io":
        monkeypatch.setattr(batch, "_execute", fatal)
    else:
        monkeypatch.setattr(batch, "_release_one", fatal)
        monkeypatch.setattr(batch, "_release_many", fatal)
    values = [request(batch, index) for index in range(8)]
    def own(value):
        arrived.wait()
        return batch._submit(value)
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(own, value) for value in values]
        results, raised = [], 0
        for future in futures:
            try:
                results.append(future.result(timeout=2))
            except signal:
                raised += 1
    assert raised >= 1 and len(results) + raised == 8
    assert all(row.state == "unknown" and row.error_code for row in results)
    assert not any(batch._runtime_counts().values())


def test_storage_pending_and_fenced_never_become_definite_active(batch, monkeypatch):
    values = (request(batch, 1), request(batch, 2))
    repository(monkeypatch, lambda *args, **kwargs: (rows_for(values, "pending")[0], rows_for(values, "fenced")[1]))
    results = batch._release_many(values, monotonic() + 1)
    assert [row.state for row in results] == ["unknown", "unknown"]
    assert [row.error_code for row in results] == ["settlement_permit_unconfirmed", "operation_settlement_fenced"]


@pytest.mark.parametrize("mutation", ["reorder", "extra", "wrong_execution", "missing"])
def test_complete_storage_identity_and_position_are_required(batch, monkeypatch, mutation):
    values = (request(batch, 1), request(batch, 2))
    rows = rows_for(values)
    if mutation == "reorder":
        rows = rows[::-1]
    elif mutation == "extra":
        rows = ({**rows[0], "arbitrary_result": True}, rows[1])
    elif mutation == "wrong_execution":
        rows = (rows[0], {**rows[1], "execution_id": "other"})
    else:
        rows = rows[:1]
    repository(monkeypatch, lambda *args, **kwargs: rows)
    with pytest.raises(RuntimeError):
        batch._release_many(values, monotonic() + 1)


def test_queued_deadline_is_not_started_and_never_invokes_storage(batch, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("排队截止不应调用仓储")
    monkeypatch.setattr(batch, "_release_one", forbidden)
    monkeypatch.setattr(batch, "_release_many", forbidden)
    result = batch._submit(request(batch, 1, deadline=monotonic() - 1))
    assert result.state == "not_started" and result.error_code == ""
    assert not any(batch._runtime_counts().values())
