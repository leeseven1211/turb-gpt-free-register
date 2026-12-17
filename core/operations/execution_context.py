"""执行许可的上下文与准入结果。"""
from __future__ import annotations

import threading
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from core.operations.concurrency_policy import ConcurrencyPolicyError
from core.storage.operations import identity
from core.storage.operations import permits


@dataclass
class ExecutionContext:
    permit_id: str
    execution_id: str
    execution_key: str
    task_type: str
    claimed_run: dict[str, Any]
    policy_revision: int = 0
    released: bool = False
    _stop: threading.Event = field(default_factory=threading.Event, repr=False)
    domain_schema: str = field(default_factory=identity.execution_schema)
    _domain_url: Any = field(default_factory=identity.execution_database, repr=False)
    settlement_ticket: Mapping | None = field(default=None, repr=False)
    settlement_domain: Any = field(default=None, repr=False)
    _release_lock: Any = field(default_factory=threading.RLock, repr=False, compare=False)
    admission_scopes: tuple[Mapping, ...] = field(default=(), repr=False)

    def __post_init__(self):
        from core.storage.database_identity import capture_database
        self._domain_url = capture_database(self._domain_url)


@dataclass(frozen=True)
class AdmissionResult:
    context: ExecutionContext | None = None
    blocked_by: tuple[str, ...] = ()

    @property
    def admitted(self) -> bool:
        return self.context is not None

    def __bool__(self) -> bool:
        return self.admitted


def heartbeat_permit(permit_id: str, execution_id: str, *, state: str | None = None,
                     schema: str | None = None, database_url: str | None = None) -> bool:
    if state is not None and state not in {"reserved", "executing", "cleaning", "debug_hold"}:
        raise ConcurrencyPolicyError("concurrency_policy_invalid", "无效执行许可状态")
    return permits.heartbeat(permit_id, execution_id, state=state, schema=schema, database_url=database_url)


def release_permit(permit_id: str, execution_id: str, reason: str = "worker_exit", *,
                   schema: str | None = None, database_url: str | None = None,
                   settlement_verified: bool = False, deadline: float | None = None,
                   handoff_ticket: Mapping | None = None) -> bool:
    options = {"settlement_verified": True} if settlement_verified else {}
    if deadline is not None:
        options["deadline"] = deadline
    if handoff_ticket is not None:
        options["handoff_ticket"] = handoff_ticket
    return permits.release(permit_id, execution_id, reason=reason, schema=schema, database_url=database_url, **options)
