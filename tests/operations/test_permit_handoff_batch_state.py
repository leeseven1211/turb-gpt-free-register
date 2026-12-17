"""归还队列发布与消费身份的离线反证；不访问数据库。"""
from time import monotonic

import pytest

from core.operations.settlement_contracts import SettlementDomain
from tests.operations.test_permit_handoff_batch import batch, request


def selected(batch, values):
    state, lane = batch._capture_state(), batch._Lane()
    lane.queued.extend(batch._Slot(value, entered=0) for value in values)
    with state.condition:
        state.lanes[values[0].domain] = lane
        group_id, members = batch._choose(state, values[0].domain, lane, monotonic())
    return state, lane, group_id, members


@pytest.mark.parametrize("fatal", [False, True])
def test_completed_results_remain_owned_until_each_original_caller_consumes(batch, monkeypatch, fatal):
    values = (request(batch, 1), request(batch, 2))
    state, lane, group_id, members = selected(batch, values)
    def perform(requests, deadline):
        if fatal:
            raise SystemExit()
        return tuple(batch._outcome(value, "released") for value in requests)
    monkeypatch.setattr(batch, "_release_many", perform)
    if fatal:
        with pytest.raises(SystemExit):
            batch._execute(state, values[0].domain, lane, group_id, members)
    else:
        batch._execute(state, values[0].domain, lane, group_id, members)
    assert batch._runtime_counts() == {"queued": 0, "selected": 0, "active_groups": 0, "unconsumed": 2, "unverified": 0}
    assert {value.request_id for value, phase in batch._owned_requests()} == {value.request_id for value in values}
    assert not batch._idle()
    assert not batch._reset_idle_runtime()
    assert batch._await_result(batch._capture_state(), values[0], lane, members[0]).state == ("unknown" if fatal else "released")
    assert batch._runtime_counts()["unconsumed"] == 1 and not batch._reset_idle_runtime()
    assert batch._await_result(batch._capture_state(), values[1], lane, members[1]).state == ("unknown" if fatal else "released")
    assert not any(batch._runtime_counts().values()) and batch._reset_idle_runtime()


def test_cancelled_queued_result_keeps_lane_until_original_caller_consumes(batch):
    value = request(batch, 1)
    slot, lane = batch._Slot(value), batch._Lane()
    with batch._capture_state().condition:
        lane.queued.append(slot)
        batch._capture_state().lanes[value.domain] = lane
        batch._cancel(batch._capture_state(), value.domain, lane, slot)
    assert batch._runtime_counts()["unconsumed"] == 1 and not batch._reset_idle_runtime()
    assert batch._await_result(batch._capture_state(), value, lane, slot).state == "not_started"
    assert not any(batch._runtime_counts().values()) and batch._reset_idle_runtime()


def test_retired_lane_cannot_remove_a_new_domain_generation_on_repeat_consumption(batch):
    value = request(batch, 1)
    retired, current = batch._Lane(), batch._Lane()
    slot = batch._Slot(value, phase="done", outcome=batch._outcome(value, "not_started"))
    with batch._capture_state().condition:
        batch._capture_state().lanes[value.domain] = current
        batch._consume(batch._capture_state(), value.domain, retired, slot)
    assert batch._capture_state().lanes[value.domain] is current
    assert batch._runtime_counts()["unverified"] == 1 and not batch._reset_idle_runtime()


def test_domain_lanes_do_not_share_active_group_budget(batch):
    first = request(batch, 1)
    domain = SettlementDomain("postgresql://other.invalid/not-contacted", "test_other", "test_other", "other")
    second = request(batch, 2, domain=domain)
    with batch._capture_state().condition:
        lane_a, lane_b = batch._Lane(), batch._Lane()
        lane_a.active.update({"first": (), "second": ()})
        lane_b.queued.append(batch._Slot(second, entered=0))
        batch._capture_state().lanes.update({first.domain: lane_a, second.domain: lane_b})
        assert batch._choose(batch._capture_state(), second.domain, lane_b, monotonic()) is not None


@pytest.mark.parametrize("mutation", ["replace_group", "change_phase", "wrong_outcome"])
def test_group_cas_conflict_retains_foreign_evidence_and_closes_runtime(batch, monkeypatch, mutation):
    values = (request(batch, 1), request(batch, 2))
    state, lane, group_id, members = selected(batch, values)
    foreign = (batch._Slot(request(batch, 3)),)
    def perform(requests, deadline):
        if mutation == "replace_group":
            lane.active[group_id] = foreign
        elif mutation == "change_phase":
            members[1].phase = "foreign"
        results = tuple(batch._outcome(value, "released") for value in requests)
        return (batch._outcome(request(batch, 9), "released"), results[1]) if mutation == "wrong_outcome" else results
    monkeypatch.setattr(batch, "_release_many", perform)
    batch._execute(state, values[0].domain, lane, group_id, members)
    assert state.error_code and batch._runtime_counts()["unverified"] == 1
    assert group_id in lane.active and not lane.completed and not batch._idle()
    assert not batch._reset_idle_runtime()
    if mutation == "replace_group":
        assert lane.active[group_id] is foreign and not foreign[0].io_done
    assert batch._await_result(state, values[0], lane, members[0]).state == "unknown"
    assert batch._submit(request(batch, 10)).state == "unknown"


def test_consumption_cannot_accept_another_requests_result(batch):
    value, other = request(batch, 1), request(batch, 2)
    state, lane = batch._capture_state(), batch._Lane()
    slot = batch._Slot(value, phase="done", outcome=batch._outcome(other, "released"))
    with state.condition:
        lane.completed.add(slot)
        state.lanes[value.domain] = lane
        result = batch._consume(state, value.domain, lane, slot)
    assert result.state == "unknown" and slot in lane.completed
    assert batch._runtime_counts()["unverified"] == 1 and not batch._idle()
