"""由原清理 caller 同步聚合精确归还，无新线程或任意回调入口。

集成前提：caller 持有自己的 context._release_lock，已真 join renewal，并由
owner 保持原责任、两项 release freeze；等待或 I/O 均不持 owner 锁。
结果只由原 caller 消费：released 清 pending 后标自己的 context/stop/clear；
active 清 pending 后恢复旧清理；not_started 保留 prior pending；unknown 设 pending。
本模块不设置 context 状态、不清 owner freeze，也不替其他 caller 取得 context 锁。
"""
from collections.abc import Mapping
import math
from time import monotonic
from uuid import uuid4

from core.operations.settlement_contracts import classify_failure
from .handoff_batch_types import HandoffOutcome, NativeHandoffRequest, _BatchState, _Lane, _Slot
from .handoff_batch_state import _cancel, _consume, _fail, _mark_io, _outcome, _publish, _retire_lane, _snapshot

_MAX_GROUP_SIZE = 8
_MAX_ACTIVE_GROUPS = 2  # 每个捕获域独立预算；全局实际 caller 仍只有原八个清理工作槽。
_COALESCE_SECONDS = .002  # 默认两毫秒；十毫秒仅能作为独立设计实验。


def _new_state():
    return _BatchState()


def _capture_state(owner=None):
    if owner is None:
        from . import settlement as owner
    state = getattr(owner, "_HANDOFF_BATCH_STATE", None)
    if type(state) is not _BatchState:
        raise RuntimeError("归还集合缺少原运行代状态")
    return state


def _until(state, request):
    return request.deadline if state.drain_deadline is None else min(request.deadline, state.drain_deadline)


def _choose(state, domain, lane, now):
    """调用方持有队列锁，且当前 caller 是存活队头；按域内 FIFO 选一组。"""
    if state.stopped or state.error_code or len(lane.active) >= _MAX_ACTIVE_GROUPS or not lane.queued:
        return None
    if (state.lanes.get(domain) is not lane or any(slot.phase != "queued" or slot.outcome is not None
            or slot.group_id is not None or slot in lane.completed for slot in lane.queued)):
        _fail(state, tuple(lane.queued))
        return None
    head = lane.queued[0]
    if len(lane.queued) < _MAX_GROUP_SIZE and now < head.entered + _COALESCE_SECONDS:
        return None
    members = []
    while lane.queued and len(members) < _MAX_GROUP_SIZE:
        slot = lane.queued.popleft()
        if _until(state, slot.request) <= now:
            slot.phase, slot.outcome = "done", _outcome(slot.request, "not_started")
            lane.completed.add(slot)
        else:
            slot.phase = "selected"
            members.append(slot)
    if not members:
        _retire_lane(state, domain, lane)
        state.condition.notify_all()
        return None
    group_id, members = uuid4().hex, tuple(members)
    for slot in members:
        slot.group_id = group_id
        slot.group_members = members
    lane.active[group_id] = members
    state.condition.notify_all()
    return group_id, members


def _release_one(request, deadline):
    from core.storage.operations import permits
    result = permits.release(request.ticket["permit_id"], request.ticket["execution_id"],
        reason=request.reason, schema=request.domain.permit_schema, database_url=request.domain.database_url,
        settlement_verified=True, deadline=deadline, handoff_ticket=request.ticket)
    if type(result) is not bool:
        raise RuntimeError("单项归还缺少精确布尔结果")
    return (_outcome(request, "released" if result else "active"),)


def _release_many(requests, deadline):
    from core.storage.operations import permits
    values = tuple({"request_id": row.request_id, "ticket": row.ticket,
                    "receipt_fingerprint": row.receipt_fingerprint, "reason": row.reason} for row in requests)
    rows = permits.release_handoffs(values, domain=requests[0].domain, deadline=deadline)
    if not isinstance(rows, tuple) or len(rows) != len(requests):
        raise RuntimeError("归还集合缺少完整有序结果")
    result = []
    for request, row in zip(requests, rows):
        expected = {"request_id": request.request_id, "permit_id": request.ticket["permit_id"],
                    "execution_id": request.ticket["execution_id"]}
        if (not isinstance(row, Mapping) or set(row) != {*expected, "state"}
                or any(type(row.get(key)) is not str or row[key] != value for key, value in expected.items())
                or row["state"] not in {"released", "active", "pending", "fenced"}):
            raise RuntimeError("归还集合的身份或结果形态不匹配")
        state = row["state"]
        result.append(_outcome(request, state if state in {"released", "active"} else "unknown",
            "operation_settlement_fenced" if state == "fenced" else
            "settlement_permit_unconfirmed" if state == "pending" else ""))
    return tuple(result)


def _execute(state, domain, lane, group_id, members):
    requests = tuple(slot.request for slot in members)
    results = tuple(_outcome(request, "unknown", "settlement_permit_unconfirmed") for request in requests)
    fatal, phase = None, "selected"
    try:
        with state.condition:
            stopped = state.stopped
            if not stopped and not _mark_io(state, domain, lane, group_id, members):
                raise RuntimeError(state.error_code)
            phase = "selected" if stopped else "io"
            deadline = min(_until(state, request) for request in requests)
        if stopped or deadline <= monotonic():
            results = tuple(_outcome(request, "not_started") for request in requests)
        else:
            results = (_release_one(requests[0], deadline) if len(requests) == 1 else
                       _release_many(requests, deadline))
    except BaseException as exc:
        code = "settlement_permit_unconfirmed"
        if isinstance(exc, Exception):
            try:
                code, _permanent = classify_failure(exc)
            except BaseException as classification_error:
                if not isinstance(classification_error, Exception):
                    fatal = classification_error
        else:
            fatal = exc
        results = tuple(_outcome(request, "unknown", code) for request in requests)
    finally:
        with state.condition:
            _publish(state, domain, lane, group_id, members, results, phase=phase)
    if fatal is not None:
        raise fatal


def _submit(request):
    """原 caller 同步等待自己的结果；选中后超时或控制信号不解除在途冻结。"""
    if type(request) is not NativeHandoffRequest:
        raise TypeError("归还聚合只接受原生有限请求")
    state, slot, lane = _capture_state(), _Slot(request), None
    try:
        with state.condition:
            if state.error_code:
                return _outcome(request, "unknown", state.error_code)
            if state.stopped:
                return _outcome(request, "not_started")
            lane = state.lanes.setdefault(request.domain, _Lane())
            existing = (tuple(lane.queued) + tuple(lane.completed)
                        + tuple(item for group in lane.active.values() for item in group))
            if any(item.request.request_id == request.request_id or (
                    item.request.ticket["permit_id"], item.request.ticket["execution_id"]) == (
                        request.ticket["permit_id"], request.ticket["execution_id"]) for item in existing):
                raise ValueError("原执行已经持有一个排队或在途归还请求")
            lane.queued.append(slot)
            state.condition.notify_all()
        return _await_result(state, request, lane, slot)
    except BaseException:
        with state.condition:
            if lane is None or (slot.phase == "queued" and slot not in lane.queued):
                if lane is not None:
                    _retire_lane(state, request.domain, lane)
                raise
            if slot.phase == "queued":
                _cancel(state, request.domain, lane, slot)
            elif slot.outcome is None:
                group = slot.group_members
                if group is not None and group[0] is slot:
                    results = tuple(_outcome(member.request, "unknown", "settlement_permit_unconfirmed")
                                    for member in group)
                    _publish(state, request.domain, lane, slot.group_id, group, results, phase=slot.phase)
                else:
                    # 包括选中后、进入 wait 前的控制信号；不能留下脱离 caller 的 I/O。
                    while slot.outcome is None and not (state.error_code and slot.io_done):
                        try:
                            state.condition.wait()
                        except BaseException:
                            pass
            if slot.phase == "done":
                _consume(state, request.domain, lane, slot)
        raise


def _await_result(state, request, lane, slot):
    interrupted = None
    while True:
        with state.condition:
            if state.error_code and (slot.phase == "queued" or slot.io_done):
                return _outcome(request, "unknown", state.error_code)
            if slot.outcome is not None:
                result = _consume(state, request.domain, lane, slot)
                if interrupted is not None:
                    raise interrupted
                return result
            now = monotonic()
            if slot.phase == "queued" and (state.stopped or _until(state, request) <= now):
                _cancel(state, request.domain, lane, slot)
                continue
            chosen = (_choose(state, request.domain, lane, now) if slot.phase == "queued"
                      and lane.queued and lane.queued[0] is slot else None)
            if chosen is not None:
                group_id, members = chosen
            else:
                timeout = None
                if slot.phase == "queued":
                    timeout = min(.05, max(0, _until(state, request) - now))
                    if len(lane.active) < _MAX_ACTIVE_GROUPS and lane.queued[0] is slot:
                        timeout = min(timeout, max(0, slot.entered + _COALESCE_SECONDS - now))
                try:
                    state.condition.wait(timeout)
                except BaseException as exc:
                    if slot.phase == "queued":
                        _cancel(state, request.domain, lane, slot)
                        raise
                    interrupted = interrupted or exc
                continue
        _execute(state, request.domain, lane, group_id, members)


def _begin_shutdown(deadline, *, owner=None):
    """只缩短未选中请求的等待；已在 I/O 中的原调用仍真实持有责任。"""
    state = _capture_state(owner)
    if type(deadline) not in (int, float) or not math.isfinite(deadline):
        raise ValueError("排空截止时间无效")
    with state.condition:
        state.drain_deadline = deadline if state.drain_deadline is None else min(state.drain_deadline, deadline)
        state.condition.notify_all()


def _reset_idle_runtime(*, owner=None):
    """仅完整空闲后的新运行代可恢复预算；不清队列、不接管原在途调用。"""
    state = _capture_state(owner)
    with state.condition:
        if state.lanes or state.error_code or state.unverified_slots or state.stopped:
            return False
        state.drain_deadline = None
        return True


def _rearm_idle_runtime(*, owner=None):
    """排空期间 owner 预算解除后，仅在原队列完整空闲时打开新一代。"""
    state = _capture_state(owner)
    if owner is not None and (getattr(owner, "_STOP", False) or getattr(owner, "_DEADLINE", None) is not None):
        return False
    with state.condition:
        if (state.stopped or state.lanes or state.error_code or state.unverified_slots):
            return False
        state.drain_deadline = None
        state.condition.notify_all()
        return True


def _runtime_counts(*, owner=None):
    state = _capture_state(owner)
    with state.condition:
        _snapshot(state)
        return {"queued": sum(len(lane.queued) for lane in state.lanes.values()),
                "selected": sum(len(group) for lane in state.lanes.values() for group in lane.active.values()),
                "active_groups": sum(len(lane.active) for lane in state.lanes.values()),
                "unconsumed": sum(len(lane.completed) for lane in state.lanes.values()),
                "unverified": int(bool(state.error_code or state.unverified_slots))}


def _owned_requests(*, owner=None):
    """供原 owner 在登记锁内核验身份；不返回槽、锁或可执行能力。"""
    state = _capture_state(owner)
    with state.condition:
        return _snapshot(state)


def _idle(*, owner=None):
    return not any(_runtime_counts(owner=owner).values())


def _stop(deadline, *, owner=None):
    state = _capture_state(owner)
    _begin_shutdown(deadline, owner=owner)
    with state.condition:
        state.stopped = True
        state.condition.notify_all()
