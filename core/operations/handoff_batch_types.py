"""原生归还集合的有限值、队列槽与运行代状态。"""
from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass, field
import math
from threading import Condition, RLock
from time import monotonic
from uuid import uuid4

from core.operations.settlement_contracts import SettlementDomain, _freeze

_FINGERPRINT = {"receipt_id", "receipt_uuid", "transition_id", "request_digest", "actual_digest"}


@dataclass(frozen=True)
class NativeHandoffRequest:
    domain: SettlementDomain = field(repr=False)
    ticket: Mapping = field(repr=False)
    receipt_fingerprint: Mapping = field(repr=False)
    reason: str
    deadline: float
    request_id: str = field(default_factory=lambda: uuid4().hex)

    def __post_init__(self):
        if (type(self.domain) is not SettlementDomain or not isinstance(self.ticket, Mapping)
                or not isinstance(self.receipt_fingerprint, Mapping) or type(self.reason) is not str
                or type(self.request_id) is not str or not self.request_id
                or type(self.deadline) not in (int, float) or not math.isfinite(self.deadline)):
            raise ValueError("原生归还请求形态无效")
        expected = {"domain_id": self.domain.domain_id, "operation_schema": self.domain.operation_schema,
                    "permit_schema": self.domain.permit_schema}
        if (any(self.ticket.get(key) != value for key, value in expected.items())
                or any(type(self.ticket.get(key)) is not str or not self.ticket[key]
                       for key in ("permit_id", "execution_id", "ticket_id"))
                or set(self.receipt_fingerprint) != _FINGERPRINT
                or type(self.receipt_fingerprint["receipt_id"]) is not int
                or self.receipt_fingerprint["receipt_id"] <= 0
                or any(type(self.receipt_fingerprint[key]) is not str or not self.receipt_fingerprint[key]
                       for key in _FINGERPRINT - {"receipt_id"})):
            raise ValueError("原生归还请求缺少精确票据或回执指纹")
        object.__setattr__(self, "ticket", _freeze(self.ticket))
        object.__setattr__(self, "receipt_fingerprint", _freeze(self.receipt_fingerprint))


@dataclass(frozen=True)
class HandoffOutcome:
    request_id: str
    permit_id: str
    execution_id: str
    state: str
    error_code: str = ""


@dataclass(eq=False)
class _Slot:
    request: NativeHandoffRequest
    entered: float = field(default_factory=monotonic)
    phase: str = "queued"
    outcome: HandoffOutcome | None = None
    group_id: str | None = None
    group_members: tuple | None = field(default=None, repr=False)
    io_done: bool = False


@dataclass
class _Lane:
    queued: deque = field(default_factory=deque)
    active: dict = field(default_factory=dict)
    completed: set = field(default_factory=set)



@dataclass
class _BatchState:
    """只归属一个结算运行代，旧在途调用始终保留捕获的原状态。"""
    condition: Condition = field(default_factory=lambda: Condition(RLock()))
    lanes: dict = field(default_factory=dict)
    drain_deadline: float | None = None
    error_code: str = ""
    unverified_slots: set = field(default_factory=set)
    stopped: bool = False
