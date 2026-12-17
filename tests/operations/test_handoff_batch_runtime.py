"""归还集合加入原 owner 的身份、计数、代次及停机；无真实数据库。"""
from threading import Event, Thread
from time import monotonic
from types import SimpleNamespace

import pytest

from core.operations import handoff_batch_runtime as runtime, permit_handoff, permit_handoff_batch as batch, settlement
from core.operations.execution_context import ExecutionContext
from core.operations.handoff_batch_state import _mark_io, _publish
from core.operations.handoff_batch_types import HandoffOutcome, NativeHandoffRequest, _Lane, _Slot
from core.operations.settlement_contracts import seal_intent
from tests.operations.settlement_coordinator_support import domain_for, registry


@pytest.fixture
def handoff_owner(registry, monkeypatch):
    from core.storage import postgres

    def forbidden(*args, **kwargs):
        raise AssertionError("归还运行代离线用例禁止真实数据库连接")

    monkeypatch.setattr(postgres, "connect", forbidden)
    monkeypatch.setattr(settlement, "_scan_domains", lambda: None)
    with settlement._LOCK:
        assert runtime.initialize(settlement)
    yield settlement
    settlement._HANDOFF_BATCH_STATE = None


def original(owner, phase="queued"):
    domain = domain_for("handoff-runtime")
    ticket = {"domain_id": domain.domain_id, "operation_schema": domain.operation_schema,
              "permit_schema": domain.permit_schema, "permit_id": "permit", "execution_id": "execution",
              "ticket_id": "ticket", "run_uuid": "run"}
    context = SimpleNamespace(permit_id="permit", execution_id="execution", settlement_domain=domain,
        _domain_url=domain.database_url, domain_schema=domain.permit_schema, settlement_ticket=ticket, released=False)
    item = owner.register_execution(context, ticket)
    fingerprint = {"receipt_id": 1, "receipt_uuid": "receipt", "transition_id": "transition",
                   "request_digest": "request", "actual_digest": "actual"}
    item._receipt = owner._freeze(fingerprint)
    item._release_inflight = item._handoff_release_inflight = True
    request = NativeHandoffRequest(domain, ticket, fingerprint, "原执行结束", monotonic() + 2)
    state = owner._HANDOFF_BATCH_STATE
    lane, slot = _Lane(), _Slot(request, entered=0)
    with state.condition:
        state.lanes[domain] = lane
        lane.queued.append(slot)
        if phase != "queued":
            group_id, members = batch._choose(state, domain, lane, monotonic())
            if phase in {"io", "done"}:
                assert _mark_io(state, domain, lane, group_id, members)
            if phase == "done":
                outcome = HandoffOutcome(request.request_id, "permit", "execution", "active")
                assert _publish(state, domain, lane, group_id, members, (outcome,), phase="io")
    return item, request, state, lane, slot


@pytest.mark.parametrize("phase", ["queued", "selected", "io", "done"])
def test_every_owned_phase_retains_exact_registry_freeze_and_drain_evidence(handoff_owner, phase):
    item, request, state, lane, slot = original(handoff_owner, phase)
    with handoff_owner._LOCK:
        assert handoff_owner._check_integrity()
        assert not handoff_owner._local_work_idle()
        assert not runtime.initialize(handoff_owner)
    assert handoff_owner._HANDOFF_BATCH_STATE is state
    counts = handoff_owner.drain_counts()
    assert counts["registered"] == counts["compensation_inflight"] == 1
    # 这些可变资格只影响后续授权，不能把原票据误报成登记丢失。
    item.error_code, item.inflight, item.callback_active = "temporary", True, True
    with handoff_owner._LOCK:
        assert handoff_owner._check_integrity()


@pytest.mark.parametrize("change", ["registry", "expected", "ticket", "receipt", "freeze", "domain"])
def test_immutable_owner_mismatch_closes_integrity_without_rebuilding(handoff_owner, change):
    item, request, state, lane, slot = original(handoff_owner)
    key = handoff_owner._key(item.execution, item.ticket)
    if change == "registry":
        handoff_owner._REGISTRY.pop(key)
    elif change == "expected":
        handoff_owner._EXPECTED.remove(key)
    elif change == "ticket":
        item.execution.settlement_ticket = {**item.ticket, "run_uuid": "foreign"}
    elif change == "receipt":
        item._receipt = {**item._receipt, "actual_digest": "foreign"}
    elif change == "freeze":
        item._handoff_release_inflight = False
    else:
        item.execution.domain_schema = "test_foreign"
    with handoff_owner._LOCK:
        assert not handoff_owner._check_integrity()
        assert handoff_owner._REGISTRY_ERROR == "settlement_registry_missing"
        assert not handoff_owner._local_work_idle()


def test_queue_error_without_valid_request_stays_nonidle_and_cannot_be_reset(handoff_owner):
    state = handoff_owner._HANDOFF_BATCH_STATE
    state.error_code = "settlement_handoff_batch_identity_conflict"
    with handoff_owner._LOCK:
        assert not handoff_owner._check_integrity()
        assert not runtime.initialize(handoff_owner)
        assert not handoff_owner._local_work_idle()
    assert handoff_owner.active_counts()["compensation_inflight"] == 1
    assert handoff_owner._HANDOFF_BATCH_STATE is state


def test_started_runtime_creates_new_state_only_after_prior_state_is_empty(handoff_owner):
    previous = handoff_owner._HANDOFF_BATCH_STATE
    assert handoff_owner.start_runtime()
    try:
        assert handoff_owner._HANDOFF_BATCH_STATE is not previous
        current = handoff_owner._HANDOFF_BATCH_STATE
        assert handoff_owner.start_runtime()
        assert handoff_owner._HANDOFF_BATCH_STATE is current
    finally:
        assert handoff_owner.stop_runtime(monotonic() + 1)


def test_shorter_deadline_reaches_queue_and_stop_is_irreversible(handoff_owner):
    item, request, state, lane, slot = original(handoff_owner)
    later, earlier = monotonic() + 2, monotonic() + 1
    assert handoff_owner.begin_shutdown(later) == later
    assert handoff_owner.begin_shutdown(earlier) == earlier
    assert state.drain_deadline == earlier
    assert not handoff_owner.stop_runtime(monotonic() + 1)
    assert state.stopped
    handoff_owner.begin_finalization(monotonic() + 2)
    assert state.stopped
    assert not handoff_owner.end_shutdown(handoff_owner._DEADLINE)
    assert handoff_owner._HANDOFF_BATCH_STATE is state


def test_live_carrier_recovers_idle_budget_before_next_original_release_without_restart(handoff_owner, monkeypatch):
    item, request, state, lane, slot = original(handoff_owner, "done")
    deadline = monotonic() + .5
    monkeypatch.setattr(handoff_owner, "_THREAD", SimpleNamespace(is_alive=lambda: True))
    handoff_owner.begin_shutdown(deadline)
    assert handoff_owner.end_shutdown(deadline)
    assert handoff_owner._DEADLINE is None
    assert state.drain_deadline == deadline
    assert not runtime.prepare_submission(handoff_owner)
    with state.condition:
        batch._consume(state, request.domain, lane, slot)
    state.drain_deadline = monotonic() - 1
    item.execution._stop = Event()
    item.execution._permit_release_error_code = ""
    monkeypatch.setattr(permit_handoff, "actors_ready", lambda context: True)
    monkeypatch.setattr("core.storage.operations.permits.release", lambda *args, **kwargs: True)
    owner = SimpleNamespace(permits=SimpleNamespace(clear_execution_exit=lambda *args: None))
    assert permit_handoff.release_locked(owner, item.execution, reason="同代重试", deadline=monotonic() + 1)
    assert item.execution.released and state.drain_deadline is None
    assert handoff_owner._HANDOFF_BATCH_STATE is state
    batch._stop(monotonic() + 1, owner=handoff_owner)
    assert not runtime.prepare_submission(handoff_owner)
    assert state.stopped
    monkeypatch.setattr(handoff_owner, "_THREAD", None)


def test_owner_stop_cannot_drop_selected_real_io(handoff_owner, monkeypatch):
    item, request, state, lane, slot = original(handoff_owner)
    with state.condition:
        group_id, members = batch._choose(state, request.domain, lane, monotonic())
    entered, resume = Event(), Event()

    def release(*args, **kwargs):
        entered.set()
        assert resume.wait(2)
        return True

    monkeypatch.setattr(batch, "_release_one", lambda request, deadline:
        (HandoffOutcome(request.request_id, "permit", "execution", "released"),) if release() else ())
    caller = Thread(target=batch._execute, args=(state, request.domain, lane, group_id, members))
    caller.start()
    try:
        assert entered.wait(.5)
        assert not handoff_owner.stop_runtime(monotonic() + .02)
        assert handoff_owner._HANDOFF_BATCH_STATE is state
        assert slot.phase == "io" and not slot.io_done
        assert handoff_owner.active_counts()["compensation_inflight"] == 1
    finally:
        resume.set()
        caller.join(1)
        assert not caller.is_alive()
    assert slot.phase == "done" and slot.io_done
    assert not handoff_owner._local_work_idle()


def test_two_original_release_callers_join_batch_when_second_idle_prepare_is_false(handoff_owner, monkeypatch):
    domain, contexts = domain_for("handoff-runtime"), []
    for index in range(2):
        identity = str(index)
        ticket = {"version": 1, "domain_id": domain.domain_id, "operation_schema": domain.operation_schema,
            "permit_schema": domain.permit_schema, "permit_id": "permit" + identity,
            "execution_id": "execution" + identity, "ticket_id": "ticket" + identity,
            "execution_key": "operation_run:" + str(index + 1), "run_id": index + 1,
            "task_id": index + 3, "run_uuid": "run" + identity, "task_uuid": "task" + identity}
        run = {"id": ticket["run_id"], "task_id": ticket["task_id"], "task_uuid": ticket["task_uuid"],
            "run_uuid": ticket["run_uuid"], "account_id": index + 5, "source_system": "native_operations",
            "task_type": "plan_check", "resource_family": "openai_interactive", "data": {"bulk_target_round_id": index + 7}}
        context = ExecutionContext(ticket["permit_id"], ticket["execution_id"], ticket["execution_key"],
            "plan_check", run, domain_schema=domain.permit_schema, _domain_url=domain.database_url,
            settlement_ticket=ticket, settlement_domain=domain)
        item = handoff_owner.register_execution(context, ticket)
        item.intent = seal_intent(kind="terminal", origin={**ticket, "lease_requirement": "final", "lease_token": "token"},
                                  payload={"status": "success"})
        item._receipt = {"receipt_id": index + 1, "receipt_uuid": "receipt" + identity,
            "transition_id": item.intent.transition_id, "request_digest": item.intent.request_digest,
            "actual_digest": "actual" + identity, "transition_kind": "terminal", "status": "success"}
        item._leases.append((SimpleNamespace(token="token", _state="release_confirmed"), "final"))
        item.callback_exited = item.release_requested = True
        item._release_inflight = item._handoff_release_inflight = True
        contexts.append(context)
    state, calls, errors, results, prepares = handoff_owner._HANDOFF_BATCH_STATE, [], [], [], []
    choose, prepare = batch._choose, runtime.prepare_submission

    def wait_for_both(state, domain, lane, now):
        return choose(state, domain, lane, now) if len(lane.queued) == 2 else None

    def prepared(owner):
        result = prepare(owner)
        prepares.append(result)
        return result

    def released(values, *, domain, deadline):
        calls.append(values)
        assert handoff_owner._check_integrity()
        return tuple({"request_id": value["request_id"], "permit_id": value["ticket"]["permit_id"],
                      "execution_id": value["ticket"]["execution_id"], "state": "released"} for value in values)

    monkeypatch.setattr(handoff_owner, "_THREAD", SimpleNamespace(is_alive=lambda: True))
    monkeypatch.setattr(batch, "_choose", wait_for_both)
    monkeypatch.setattr(runtime, "prepare_submission", prepared)
    monkeypatch.setattr("core.storage.operations.permits.release_handoffs", released)
    owner = SimpleNamespace(permits=SimpleNamespace(clear_execution_exit=lambda *args: None))

    def caller(context):
        try:
            with context._release_lock:
                results.append(permit_handoff.release_locked(owner, context, reason="原执行归还", deadline=monotonic() + 1))
        except BaseException as error:
            errors.append(error)

    threads = [Thread(target=caller, args=(context,)) for context in contexts]
    try:
        threads[0].start()
        with state.condition:
            assert state.condition.wait_for(lambda: batch._runtime_counts(owner=handoff_owner)["queued"] == 1, timeout=.5)
        threads[1].start()
        for thread in threads:
            thread.join(1)
        assert not errors and results == [True, True]
        assert prepares == [True, False]
        assert len(calls) == 1 and len(calls[0]) == 2
        assert all(context.released and context._stop.is_set() for context in contexts)
        assert batch._idle(owner=handoff_owner) and handoff_owner._HANDOFF_BATCH_STATE is state
    finally:
        for thread in threads:
            if thread.ident is not None:
                thread.join(1)
        monkeypatch.setattr(handoff_owner, "_THREAD", None)
