"""终态组的有限进程内责任状态；调用方保持 owner→queue 锁序。"""
from collections import deque
from dataclasses import dataclass, field
from threading import Condition, RLock
from time import monotonic

from .native_terminal_submit import NativeTerminalSubmit
from .terminal_submit_failure import _Failure


@dataclass(eq=False)
class _Request:
    item: object
    submit: NativeTerminalSubmit
    intent: object
    deadline: float
    entered: float = field(default_factory=monotonic)
    stage: str = 'queued'
    outcome: object = None
    failure: _Failure | None = None
    group: object = None
    scalar_only: bool = False


@dataclass(frozen=True, eq=False)
class _Group:
    owner: _Request
    members: tuple
    token: object = field(default_factory=object)

    def __getitem__(self, index):
        return self.members[index]

    def __iter__(self):
        return iter(self.members)

    def __len__(self):
        return len(self.members)


@dataclass
class _Lane:
    queued: deque = field(default_factory=deque)
    selector: _Request | None = None
    active_groups: dict = field(default_factory=dict)
    completed: set = field(default_factory=set)


@dataclass
class _State:
    condition: Condition = field(default_factory=lambda: Condition(RLock()))
    lanes: dict = field(default_factory=dict)
    error: bool = False


def _used_actors(lane):
    used = [set() for _ in range(4)]
    for group in lane.active_groups.values():
        for request in group:
            for value, identities in zip(request.submit.actors(), used):
                identities.add(value)
    return used


def _runnable(request, used, now, shutdown):
    deadline = min(request.deadline, shutdown) if shutdown is not None else request.deadline
    return deadline > now and all(value not in identities for value, identities in
                                  zip(request.submit.actors(), used))


def _first(lane, now, shutdown):
    used = _used_actors(lane)
    return next((request for request in lane.queued if _runnable(request, used, now, shutdown)), None)


def _idle(lane):
    return not (lane.queued or lane.active_groups or lane.completed or lane.selector)


def _counts(state):
    with state.condition:
        return {'queued': sum(len(lane.queued) for lane in state.lanes.values()),
                'inflight': sum(sum(len(group) for group in lane.active_groups.values()) + len(lane.completed)
                                for lane in state.lanes.values()),
                'leaders': sum(len(lane.active_groups) + int(lane.selector is not None)
                               for lane in state.lanes.values())}


def _verify(owner, state, maximum):
    registered = {id(item): item for item in owner._REGISTRY.values()}
    seen, responsibilities = set(), set()
    with state.condition:
        if state.error:
            return False
        for key, lane in state.lanes.items():
            if len(lane.active_groups) > maximum:
                return False
            queued = tuple(lane.queued)
            if lane.selector is not None and not any(lane.selector is request for request in queued):
                return False
            active, used = [], [set() for _ in range(4)]
            for token, group in lane.active_groups.items():
                if (token is not group.token or not 1 <= len(group) <= 8
                        or not any(group.owner is request for request in group)
                        or (any(request.scalar_only for request in group) and len(group) != 1)):
                    return False
                for request in group:
                    if request.group is not group or not _runnable(request, used, float('-inf'), None):
                        return False
                    for value, identities in zip(request.submit.actors(), used):
                        identities.add(value)
                    active.append(request)
            for stage, members in (('queued', queued), ('active', active), ('done', lane.completed)):
                for request in members:
                    if (id(request) in seen or id(request.item) in responsibilities
                            or registered.get(id(request.item)) is not request.item
                            or not request.item.inflight or request.item.intent is not request.intent
                            or request.item._submit is not request.submit or request.stage != stage
                            or type(request.scalar_only) is not bool
                            or (stage != 'active' and request.group is not None)
                            or key != (request.submit.domain, request.submit.batch_id)
                            or owner._key(request.item.execution, request.item.ticket) not in owner._EXPECTED):
                        return False
                    seen.add(id(request))
                    responsibilities.add(id(request.item))
    return True
