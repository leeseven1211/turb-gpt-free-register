"""归还集合的精确状态转换；身份冲突保留原证据并使运行代关闭。"""
from .handoff_batch_types import HandoffOutcome, NativeHandoffRequest, _Slot


def _outcome(request, state, code=""):
    return HandoffOutcome(request.request_id, request.ticket["permit_id"], request.ticket["execution_id"], state, code)


def _fail(state, slots=()):
    state.unverified_slots.update(slots)
    state.error_code = "settlement_handoff_batch_identity_conflict"
    state.condition.notify_all()
    return False


def _retire_lane(state, domain, lane):
    if (not lane.queued and not lane.active and not lane.completed and not state.error_code
            and state.lanes.get(domain) is lane):
        state.lanes.pop(domain)


def _group_matches(state, domain, lane, group_id, members, phase):
    return (state.lanes.get(domain) is lane and lane.active.get(group_id) is members
        and 1 <= len(members) <= 8 and len(set(members)) == len(members)
        and all(type(slot) is _Slot and slot.group_id == group_id and slot.group_members is members
                and slot.phase == phase and slot.outcome is None
                and slot not in lane.completed and slot not in lane.queued for slot in members))


def _mark_io(state, domain, lane, group_id, members):
    if state.error_code or not _group_matches(state, domain, lane, group_id, members, "selected"):
        return _fail(state, members)
    for slot in members:
        slot.phase = "io"
    return True


def _publish(state, domain, lane, group_id, members, results, *, phase):
    valid = (_group_matches(state, domain, lane, group_id, members, phase)
        and type(results) is tuple and len(results) == len(members)
        and all(type(result) is HandoffOutcome and result.request_id == slot.request.request_id
            and result.permit_id == slot.request.ticket["permit_id"]
            and result.execution_id == slot.request.ticket["execution_id"]
            and result.state in {"released", "active", "not_started", "unknown"}
            for slot, result in zip(members, results)))
    if not valid:
        # 只标记此 caller 捕获的原组已退出；不改被索引替换进来的 foreign Slot。
        original = [slot for slot in members if slot.group_id == group_id and slot.group_members is members]
        for slot in original:
            slot.io_done = True
        return _fail(state, original)
    for slot, result in zip(members, results):
        slot.io_done = True
        slot.phase, slot.outcome = "done", result
        lane.completed.add(slot)
    del lane.active[group_id]
    _retire_lane(state, domain, lane)
    state.condition.notify_all()
    return True


def _consume(state, domain, lane, slot):
    if (state.lanes.get(domain) is not lane or slot not in lane.completed or slot.phase != "done"
            or type(slot.outcome) is not HandoffOutcome or slot.outcome.request_id != slot.request.request_id
            or slot.outcome.permit_id != slot.request.ticket["permit_id"]
            or slot.outcome.execution_id != slot.request.ticket["execution_id"] or slot in lane.queued
            or any(slot in group for group in lane.active.values())):
        _fail(state, (slot,))
        return _outcome(slot.request, "unknown", state.error_code)
    lane.completed.remove(slot)
    slot.phase = "consumed"
    _retire_lane(state, domain, lane)
    state.condition.notify_all()
    return slot.outcome


def _cancel(state, domain, lane, slot):
    if (state.lanes.get(domain) is not lane or slot.phase != "queued" or slot not in lane.queued
            or slot.outcome is not None or slot in lane.completed or slot.group_id is not None):
        return _fail(state, (slot,))
    lane.queued.remove(slot)
    slot.phase, slot.outcome = "done", _outcome(slot.request, "not_started")
    lane.completed.add(slot)
    state.condition.notify_all()
    return True


def _snapshot(state):
    """调用方持队列锁；结构错误保留原索引，快照只交付有限请求与阶段。"""
    slots, seen = [], set()
    for domain, lane in state.lanes.items():
        groups = [*lane.queued, *lane.completed, *(slot for group in lane.active.values() for slot in group)]
        for slot in groups:
            if (type(slot) is not _Slot or type(slot.request) is not NativeHandoffRequest
                    or slot in seen or slot.request.domain != domain):
                _fail(state)
                continue
            seen.add(slot)
            slots.append(slot)
        if any(slot.phase != "queued" or slot.outcome is not None or slot.group_id is not None for slot in lane.queued):
            _fail(state)
        for key, members in lane.active.items():
            phase = members[0].phase if members else ""
            if phase not in {"selected", "io"} or not _group_matches(state, domain, lane, key, members, phase):
                _fail(state)
        if any(slot.phase != "done" or type(slot.outcome) is not HandoffOutcome
                or slot.outcome.request_id != slot.request.request_id
                or slot.outcome.permit_id != slot.request.ticket["permit_id"]
                or slot.outcome.execution_id != slot.request.ticket["execution_id"] for slot in lane.completed):
            _fail(state)
    slots.extend(slot for slot in state.unverified_slots if type(slot) is _Slot and slot not in seen)
    return tuple((slot.request, slot.phase) for slot in slots)
