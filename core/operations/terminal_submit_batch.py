"""原调用线程轮流提交有限原生终态组；所有调用者同步等待真实结果。"""
from collections.abc import Mapping
from time import monotonic

from .native_terminal_submit import NativeTerminalSubmit
from .settlement_contracts import OperationSettlementPending, _freeze, thaw
from .terminal_submit_failure import _Failure
from .terminal_submit_state import (
    _Group, _Lane, _Request, _State, _counts, _first, _idle, _runnable, _used_actors, _verify,
)

_MAX_ACTIVE_GROUPS = 8


def _state(owner):
    with owner._LOCK:
        state = getattr(owner, '_TERMINAL_SUBMIT_STATE', None)
        if state is None:
            state = _State()
            owner._TERMINAL_SUBMIT_STATE = state
        return state


def _snapshot(owner):
    # 永远在队列锁外取得 owner 状态，状态采样只使用 owner→queue 锁序。
    with owner._LOCK:
        return bool(owner._STOP), owner._DEADLINE


def _deadline(request, shutdown):
    return min(request.deadline, shutdown) if shutdown is not None else request.deadline


def _discard(state, key, lane, request):
    lane.queued.remove(request)
    request.stage = 'abandoned'
    if lane.selector is request:
        lane.selector = None
    if _idle(lane) and state.lanes.get(key) is lane:
        state.lanes.pop(key, None)
    state.condition.notify_all()


def _select(lane, shutdown, now, owner):
    chosen, identities = [], _used_actors(lane)
    for request in tuple(lane.queued):
        if ((owner.scalar_only and request is not owner)
                or (not owner.scalar_only and request.scalar_only)
                or not _runnable(request, identities, now, shutdown)):
            continue
        chosen.append(request)
        for value, used in zip(request.submit.actors(), identities):
            used.add(value)
        if len(chosen) == 8:
            break
    if not any(owner is request for request in chosen):
        raise OperationSettlementPending('terminal_batch_runner_not_selected')
    group = _Group(owner, tuple(chosen))
    for request in group:
        lane.queued.remove(request)
        request.stage, request.group = 'active', group
    lane.active_groups[group.token] = group
    lane.selector = None
    return group


def _choose(owner, state, key, lane, request):
    # 与停止发布采用 owner→queue 的短锁序，选择完成后其他原调用者即可接续。
    with owner._LOCK, state.condition:
        if state.error:
            raise OperationSettlementPending('terminal_batch_registry_unproved')
        if request.stage != 'queued' or lane.selector is not request:
            return None
        shutdown, now = owner._DEADLINE, monotonic()
        if owner._STOP or now >= _deadline(request, shutdown):
            _discard(state, key, lane, request)
            raise OperationSettlementPending('terminal_batch_queued_deadline')
        if len(lane.active_groups) >= _MAX_ACTIVE_GROUPS or _first(lane, now, shutdown) is not request:
            lane.selector = None
            state.condition.notify_all()
            return None
        group = _select(lane, shutdown, now, request)
        state.condition.notify_all()
        return group


def _validated(group, results):
    if type(results) is not tuple or len(results) != len(group):
        raise OperationSettlementPending('terminal_batch_result_shape_mismatch')
    outcomes = []
    for request, result in zip(group, results):
        if not isinstance(result, Mapping):
            raise OperationSettlementPending('terminal_batch_result_shape_mismatch')
        if set(result) == {'fallback'} and result['fallback'] is True:
            outcomes.append(None)
            continue
        receipt = result.get('receipt')
        if (set(result) != {'receipt'} or not isinstance(receipt, Mapping)
                or receipt.get('transition_id') != request.intent.transition_id
                or receipt.get('request_digest') != request.intent.request_digest):
            raise OperationSettlementPending('terminal_batch_receipt_identity_mismatch')
        outcomes.append(_freeze(receipt))
    return tuple(outcomes)


def _publish(state, key, lane, group, *, outcomes=(), failure=None):
    with state.condition:
        if (lane.active_groups.get(group.token) is not group
                or not any(group.owner is request for request in group)
                or any(request.group is not group or request.stage != 'active' for request in group)):
            state.error = True
            state.condition.notify_all()
            raise OperationSettlementPending('terminal_batch_group_identity_mismatch')
        for index, request in enumerate(group):
            request.outcome = outcomes[index] if failure is None else None
            request.failure, request.stage, request.group = failure, 'done', None
        lane.active_groups.pop(group.token)
        lane.completed.update(group)
        state.condition.notify_all()


def _consume(state, key, lane, request):
    with state.condition:
        lane.completed.discard(request)
        if _idle(lane) and state.lanes.get(key) is lane:
            state.lanes.pop(key, None)


def _requeue_scalar(state, lane, request):
    """只把明确未写的回退移回原队列，同一责任不会同时出现在两个集合。"""
    with state.condition:
        if request.scalar_only or request not in lane.completed or request.stage != 'done':
            raise OperationSettlementPending('terminal_batch_scalar_reentry_unproved')
        lane.completed.remove(request)
        request.scalar_only, request.stage = True, 'queued'
        lane.queued.append(request)
        state.condition.notify_all()


def _interrupted(state, key, lane, request):
    with state.condition:
        group = request.group
        if group is not None and group.owner is request and not state.error:
            # 仅本组原执行者能在其同步调用退出后发布本组；不触碰其他在途组。
            _publish(state, key, lane, group, failure=_Failure('pending'))
        while request.stage == 'active':
            if state.error:
                raise OperationSettlementPending('terminal_batch_registry_unproved')
            try:
                state.condition.wait(.01)
            except BaseException:
                continue
        if request in lane.queued:
            _discard(state, key, lane, request)
        else:
            _consume(state, key, lane, request)


def _execute(owner, state, key, lane, group):
    try:
        from core.storage.operations import settlements

        stopped, shutdown = _snapshot(owner)
        deadline = min(_deadline(request, shutdown) for request in group)
        if stopped or deadline <= monotonic():
            raise OperationSettlementPending('terminal_batch_not_started_before_deadline')
        if len(group) == 1:
            # 原调用者在本组内同步执行标量事务，真实退出前保留工作槽和 actors。
            request = group.owner
            results = ({'receipt': request.submit(request.intent, deadline)},)
        else:
            results = settlements.submit_managed_terminals(
                tuple(request.intent for request in group), domain=group[0].submit.domain, deadline=deadline)
        outcomes = _validated(group, results)
    except BaseException as error:
        # 原 leader 重抛自己的异常；其余成员只得到不含私有原文的独立失败。
        failure = _Failure.capture(error, single=len(group) == 1)
        _publish(state, key, lane, group, failure=failure)
        if isinstance(error, Exception) and failure.kind == 'pending':
            raise failure.exception() from None
        raise
    _publish(state, key, lane, group, outcomes=outcomes)


def _wait(owner, state, key, lane, request):
    while True:
        stopped, shutdown = _snapshot(owner)
        choose = False
        with state.condition:
            if state.error:
                raise OperationSettlementPending('terminal_batch_registry_unproved')
            if request.stage == 'done':
                break
            if request.stage == 'active':
                # 已选责任即使逾期也不能先返回，原在途责任持续到真实结果。
                state.condition.wait(.01)
                continue
            now, effective = monotonic(), _deadline(request, shutdown)
            if stopped or now >= effective:
                _discard(state, key, lane, request)
                raise OperationSettlementPending('terminal_batch_queued_deadline')
            if (lane.selector is None and len(lane.active_groups) < _MAX_ACTIVE_GROUPS
                    and _first(lane, now, shutdown) is request):
                lane.selector = request
            if lane.selector is request:
                until = min(request.entered + .002, effective)
                if request.scalar_only or len(lane.queued) >= 2 or now >= until:
                    choose = True
                else:
                    state.condition.wait(until - now)
            else:
                state.condition.wait(min(.01, effective - now))
        if choose:
            group = _choose(owner, state, key, lane, request)
            if group:
                _execute(owner, state, key, lane, group)


def submit(owner, item, *, deadline):
    """须在原 _operation_deadline 和 item.inflight 责任内调用。"""
    method, intent = item._submit, item.intent
    if type(method) is not NativeTerminalSubmit or not method.eligible(intent):
        return method(intent, deadline)
    state, key = _state(owner), (method.domain, method.batch_id)
    request = _Request(item, method, intent, float(deadline))
    lane = None
    try:
        with state.condition:
            lane = state.lanes.setdefault(key, _Lane())
            lane.queued.append(request)
            state.condition.notify_all()
        while True:
            _wait(owner, state, key, lane, request)
            if request.failure is not None or request.outcome is not None:
                _consume(state, key, lane, request)
                break
            _requeue_scalar(state, lane, request)
    except BaseException:
        if lane is not None:
            _interrupted(state, key, lane, request)
        raise
    if request.failure is not None:
        raise request.failure.exception()
    return thaw(request.outcome)


def runtime_counts(owner):
    state = getattr(owner, '_TERMINAL_SUBMIT_STATE', None)
    return _counts(state) if state is not None else {'queued': 0, 'inflight': 0, 'leaders': 0}


def verify(owner):
    """调用方持 owner 锁；逐组核对原责任，不重建遗失状态。"""
    state = getattr(owner, '_TERMINAL_SUBMIT_STATE', None)
    return state is None or _verify(owner, state, _MAX_ACTIVE_GROUPS)
