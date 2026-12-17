"""保存原执行责任，并登记本地资源和回调的状态。"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
import time
from typing import Any, Callable

from .settlement_route_scope import RouteScope
from . import handoff_batch_runtime, settlement_reservation, settlement_workers

from .settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending,
    SettlementIntent, thaw,
)


@dataclass(eq=False)
class _Cleanup:
    handle: Any = field(repr=False)
    key: str
    blocking: bool
    before_transition: bool
    confirmed: bool = False


@dataclass(eq=False)
class ExecutionResponsibility:
    execution: Any = field(repr=False)
    ticket: Mapping = field(repr=False)
    intent: SettlementIntent | None = None
    _receipt: Any = field(default=None, repr=False)
    _disposition: Any = field(default=None, repr=False)
    _submit: Callable | None = field(default=None, repr=False)
    _leases: list = field(default_factory=list, repr=False)
    _cleanups: list = field(default_factory=list, repr=False)
    callback_active: bool = False
    _callback_started: bool = False
    callback_exited: bool = False
    release_requested: bool = False
    released: bool = False
    inflight: bool = False
    _release_inflight: bool = False
    _handoff_release_inflight: bool = False
    _handoff_release_pending: bool = False
    error_code: str = ""
    stage: str = "callback"
    created_at: float = field(default_factory=time.monotonic)
    next_attempt: float = 0.0
    attempts: int = 0
    reason: str = "worker_exit"
    _durable_pending: bool = False
    _reconcile_required: bool = False
    _blocked_error: str = ""
    _blocked_cleanup: Any = field(default=None, repr=False)
    _account_scope: tuple[int, str] | RouteScope | None = field(default=None, repr=False)
    _scope_error: str = ""
    _resource_generation: int = 0
    _resource_mutations: int = 0
    _worker_requested: bool = False

    @property
    def receipt(self):
        return thaw(self._receipt)

    @property
    def disposition(self):
        return thaw(self._disposition)


def _key(execution, ticket=None):
    domain = getattr(execution, "settlement_domain", None)
    domain_id = getattr(domain, "domain_id", "") or (ticket or {}).get("domain_id", "")
    return (str(domain_id), str(execution.permit_id), str(execution.execution_id))


def _find(owner, execution):
    key = owner._key(execution)
    owner._check_integrity()
    item = owner._REGISTRY.get(key)
    if item is None and key in owner._EXPECTED:
        owner._check_integrity()
    if item is None and not key[0]:
        matches = [item for ident, item in owner._REGISTRY.items() if ident[1:] == key[1:]]
        item = matches[0] if len(matches) == 1 else None
    if item is None:
        retired = getattr(execution, "_settlement_responsibility", None)
        if retired is not None and retired.execution is execution and retired.released:
            return retired
    return item


def responsibility(owner, execution):
    with owner._LOCK:
        return owner._find(execution)


def register_execution(owner, execution, ticket):
    frozen = owner._freeze(ticket)
    if not isinstance(frozen, Mapping):
        raise TypeError("settlement ticket must be a mapping")
    for name in ("permit_id", "execution_id"):
        if str(frozen.get(name, "")) != str(getattr(execution, name)):
            raise OperationSettlementFenced("settlement_ticket_identity_mismatch")
    with owner._CONDITION:
        key = owner._key(execution, frozen)
        if not owner._check_integrity():
            raise OperationSettlementFenced("settlement_registry_missing")
        if key in owner._EXPECTED and key not in owner._REGISTRY:
            owner._check_integrity()
            raise OperationSettlementFenced("settlement_registry_missing")
        prior = owner._REGISTRY.get(key)
        if prior is not None:
            if prior.ticket != frozen:
                raise OperationSettlementConflict("settlement_ticket_conflict")
            return prior
        # Never evict pending in-memory results to pretend they are durable.
        for ident in [ident for ident, item in owner._REGISTRY.items() if item.released]:
            owner._REGISTRY.pop(ident)
        reserved = settlement_reservation.has_credit(owner)
        if len(owner._EXPECTED) + owner._RESERVATIONS - int(reserved) >= owner._MAX_RESPONSIBILITIES:
            if owner._ADMISSION is not None:
                owner._ADMISSION.block("settlement")
            raise OperationSettlementPending("settlement_registry_capacity")
        item = owner.ExecutionResponsibility(execution, frozen)
        domain = getattr(execution, "settlement_domain", None)
        if domain is not None:
            owner._remember_domain(domain)
        setattr(execution, "_settlement_responsibility", item)
        owner._REGISTRY[key] = item
        owner._EXPECTED.add(key)
        if reserved:
            settlement_reservation.consume(owner)
        owner._update_admission()
        owner._CONDITION.notify_all()
        return item


def callback_started(owner, execution):
    with owner._CONDITION:
        if (not owner._check_integrity() or not owner._check_carrier_health()
                or (owner._THREAD is not None and owner._STOP)):
            return False
        item = owner._find(execution)
        if item is None:
            return True
        if item.callback_exited:
            return False
        if item.intent is not None and item.intent.payload.get("subtype") == "unstarted_rollback":
            return False
        if item.callback_active:
            return False
        item.callback_active = True
        item._callback_started = True
        owner._CONDITION.notify_all()
        return True


def callback_exited(owner, execution):
    with owner._CONDITION:
        item = owner._find(execution)
        if item is not None:
            item.callback_active = False
            item.callback_exited = True
            owner._update_admission()
            owner._CONDITION.notify_all()
    if item is not None:
        settlement_workers.request_progress(owner, item)


def register_lease(owner, execution, lease, *, scope_kind="final"):
    if scope_kind not in {"final", "step"}:
        raise ValueError("unknown settlement lease scope")
    with owner._CONDITION:
        item = owner._find(execution)
        if item is None:
            raise OperationSettlementFenced("settlement_responsibility_missing")
        if item.intent is not None:
            raise OperationSettlementConflict("settlement_already_frozen")
        if any(old is lease for old, _ in item._leases):
            return lease
        if any(not owner._lease_confirmed(old) for old, _ in item._leases):
            raise OperationSettlementPending("settlement_previous_scope_unconfirmed")
        item._leases.append((lease, scope_kind))
        owner._CONDITION.notify_all()
        return lease


def register_cleanup(owner, execution, cleanup, *, key, blocking=True, before_transition=False):
    """Attach one existing, identity-bound local cleanup handle.

    ``cleanup`` is intentionally an object with a ``release`` method rather
    than a callable or serialized work item.  The carrier may invoke only
    this exact handle after callback ownership has ended.
    """
    if not key or not isinstance(key, str):
        raise ValueError("cleanup key is required")
    release = getattr(cleanup, "release", None)
    if not callable(release):
        raise TypeError("cleanup must expose release(deadline=...)")
    before_transition = bool(before_transition or getattr(cleanup, "before_transition", False))
    with owner._CONDITION:
        item = owner._find(execution)
        if item is None:
            raise OperationSettlementFenced("settlement_responsibility_missing")
        if item.released or item._release_inflight or item._handoff_release_inflight:
            raise OperationSettlementConflict("settlement_release_already_started")
        for old in item._cleanups:
            if old.key == key:
                if (old.handle is cleanup and old.blocking == bool(blocking)
                        and old.before_transition == before_transition):
                    return cleanup
                raise OperationSettlementConflict("settlement_cleanup_conflict")
        if before_transition and item._receipt is not None:
            raise OperationSettlementConflict("settlement_transition_already_confirmed")
        item._cleanups.append(owner._Cleanup(cleanup, key, bool(blocking), before_transition))
        owner._update_admission()
        owner._CONDITION.notify_all()
        return cleanup


def _failure(owner, item, exc):
    # Error strings can contain a DSN, SQL parameters, tokens or remote data.
    if isinstance(exc, OperationSettlementConflict):
        item.error_code = exc.code
        item._reconcile_required = True
    elif isinstance(exc, OperationSettlementFenced):
        item.error_code = exc.code
        item._reconcile_required = True
    else:
        item.error_code, permanent = owner.classify_failure(exc)
        item._blocked_error = item.error_code if permanent else ""
    item.attempts += 1
    item.next_attempt = owner.time.monotonic() + min(5.0, 0.05 * 2 ** min(item.attempts, 7))


def _check_integrity(owner):
    """Independent bounded membership evidence never reconstructs ownership."""
    actual = {key for key, item in owner._REGISTRY.items() if not item.released}
    from . import terminal_submit_batch
    if (actual != owner._EXPECTED or not terminal_submit_batch.verify(owner)
            or not handoff_batch_runtime.verify(owner)):
        owner._REGISTRY_ERROR = "settlement_registry_missing"
    if owner._REGISTRY_ERROR and owner._ADMISSION is not None:
        owner._ADMISSION.block("settlement_registry_missing")
    return not owner._REGISTRY_ERROR


def _has_authority(item):
    return item._receipt is not None or item._disposition is not None


def _local_work_idle(owner):
    from . import terminal_submit_batch
    return (not (owner._EXPECTED or owner._RESERVATIONS or owner._SCAN_INFLIGHT or owner._CLEANUP_FUTURES
                 or any(terminal_submit_batch.runtime_counts(owner).values())) and handoff_batch_runtime.idle(owner)
            and all(item.released and not item.inflight and not item._release_inflight
                    and not item._handoff_release_inflight and not item.callback_active
                    for item in owner._REGISTRY.values()))
