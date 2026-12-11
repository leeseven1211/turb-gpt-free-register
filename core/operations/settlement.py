"""One lifecycle-owned carrier for execution-local storage settlement.

The registry retains original responsibilities; it never queues or invokes a
business handler. Storage and physical release run outside the registry lock,
so status and bounded shutdown remain available during uninterruptible I/O.
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
import inspect as inspect
import logging
import sys
import threading
import time
from typing import Any, Callable
from types import SimpleNamespace as SimpleNamespace

from . import settlement_cleanup, settlement_transitions
from .settlement_admission import (
    reserve_admission as reserve_admission,
    _pending_tails as _pending_tails,
    resource_change as resource_change,
    _cleanup_account_local as _cleanup_account_local,
    _local_account_scope as _local_account_scope,
    _scope_is_proven as _scope_is_proven,
    _scope_in_storage as _scope_in_storage,
    _update_admission as _update_admission,
    _candidate_scope as _candidate_scope,
    _candidate_fits as _candidate_fits,
    claim_scope_may_match as claim_scope_may_match,
    _claim_healthy as _claim_healthy,
    claim_allowed as claim_allowed,
)
from .settlement_contracts import (
    CleanupDiagnosticReadUnavailable, OperationSettlementConflict, OperationSettlementFenced,
    OperationSettlementPending, SettlementIntent, _freeze, same_intent as same_intent, thaw, classify_failure,
)

from .settlement_resource_evidence import (
    _lease_confirmed as _lease_confirmed,
    _confirmed as _confirmed,
    _cleanup_confirmed as _cleanup_confirmed,
    _resources_pending as _resources_pending,
    _precleanup_pending as _precleanup_pending,
)
from .settlement_status import count_owned_responsibilities, project_runtime_status, runtime_error_codes

logger = logging.getLogger(__name__)
# 协调器提供唯一的状态与可替换入口，步骤模块经参数使用原绑定。
_OWNER = sys.modules[__name__]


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
    _account_scope: tuple[int, str] | None = None
    _scope_error: str = ""
    _resource_generation: int = 0
    _resource_mutations: int = 0

    @property
    def receipt(self):
        return thaw(self._receipt)

    @property
    def disposition(self):
        return thaw(self._disposition)


_REGISTRY: dict[tuple[str, str, str], ExecutionResponsibility] = {}
_EXPECTED: set[tuple[str, str, str]] = set()
_REGISTRY_ERROR = ""
_CARRIER_ERROR = ""
_DOMAINS = {}
_SCAN_INFLIGHT = 0
_SCAN_ERROR = ""
_SCAN_NEXT: dict[str, float] = {}
_SCAN_FAILURES: dict[str, int] = {}
_SCAN_BLOCKED: dict[str, str] = {}
_SCAN_DIAGNOSTICS: dict[str, dict] = {}
_MAX_DOMAINS = 64
_LOCK = threading.RLock()
_CONDITION = threading.Condition(_LOCK)
_THREAD: threading.Thread | None = None
_STOP = False
_STOP_WITH_PENDING = False
_STARTED = False
_DEADLINE: float | None = None
_ADMISSION = None
_MAX_RESPONSIBILITIES = 4096
_ATTEMPT_SECONDS = 5.0
_OPERATION_DEADLINES: dict[object, float] = {}
_RESERVATIONS = 0
_RESERVATION: ContextVar[list | None] = ContextVar("settlement_admission_reservation", default=None)


def _key(execution, ticket=None):
    domain = getattr(execution, "settlement_domain", None)
    domain_id = getattr(domain, "domain_id", "") or (ticket or {}).get("domain_id", "")
    return (str(domain_id), str(execution.permit_id), str(execution.execution_id))


def _find(execution):
    key = _key(execution)
    _check_integrity()
    item = _REGISTRY.get(key)
    if item is None and key in _EXPECTED:
        _check_integrity()
    if item is None and not key[0]:
        matches = [item for ident, item in _REGISTRY.items() if ident[1:] == key[1:]]
        item = matches[0] if len(matches) == 1 else None
    if item is None:
        retired = getattr(execution, "_settlement_responsibility", None)
        if retired is not None and retired.execution is execution and retired.released:
            return retired
    return item


def responsibility(execution):
    with _LOCK:
        return _find(execution)


def register_execution(execution, ticket):
    global _RESERVATIONS
    frozen = _freeze(ticket)
    if not isinstance(frozen, Mapping):
        raise TypeError("settlement ticket must be a mapping")
    for name in ("permit_id", "execution_id"):
        if str(frozen.get(name, "")) != str(getattr(execution, name)):
            raise OperationSettlementFenced("settlement_ticket_identity_mismatch")
    with _CONDITION:
        key = _key(execution, frozen)
        if not _check_integrity():
            raise OperationSettlementFenced("settlement_registry_missing")
        if key in _EXPECTED and key not in _REGISTRY:
            _check_integrity()
            raise OperationSettlementFenced("settlement_registry_missing")
        prior = _REGISTRY.get(key)
        if prior is not None:
            if prior.ticket != frozen:
                raise OperationSettlementConflict("settlement_ticket_conflict")
            return prior
        # Never evict pending in-memory results to pretend they are durable.
        for ident in [ident for ident, item in _REGISTRY.items() if item.released]:
            _REGISTRY.pop(ident)
        reservation = _RESERVATION.get()
        reserved = bool(reservation is not None and not reservation[0])
        if len(_EXPECTED) + _RESERVATIONS - int(reserved) >= _MAX_RESPONSIBILITIES:
            if _ADMISSION is not None:
                _ADMISSION.block("settlement")
            raise OperationSettlementPending("settlement_registry_capacity")
        item = ExecutionResponsibility(execution, frozen)
        domain = getattr(execution, "settlement_domain", None)
        if domain is not None:
            _remember_domain(domain)
        setattr(execution, "_settlement_responsibility", item)
        _REGISTRY[key] = item
        _EXPECTED.add(key)
        if reserved:
            reservation[0] = True
            _RESERVATIONS -= 1
        _update_admission()
        _CONDITION.notify_all()
        return item


def callback_started(execution):
    with _CONDITION:
        if (not _check_integrity() or not _check_carrier_health()
                or (_THREAD is not None and _STOP)):
            return False
        item = _find(execution)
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
        _CONDITION.notify_all()
        return True


def callback_exited(execution):
    with _CONDITION:
        item = _find(execution)
        if item is not None:
            item.callback_active = False
            item.callback_exited = True
            _update_admission()
            _CONDITION.notify_all()


def register_lease(execution, lease, *, scope_kind="final"):
    if scope_kind not in {"final", "step"}:
        raise ValueError("unknown settlement lease scope")
    with _CONDITION:
        item = _find(execution)
        if item is None:
            raise OperationSettlementFenced("settlement_responsibility_missing")
        if item.intent is not None:
            raise OperationSettlementConflict("settlement_already_frozen")
        if any(old is lease for old, _ in item._leases):
            return lease
        if any(not _lease_confirmed(old) for old, _ in item._leases):
            raise OperationSettlementPending("settlement_previous_scope_unconfirmed")
        item._leases.append((lease, scope_kind))
        _CONDITION.notify_all()
        return lease


def register_cleanup(execution, cleanup, *, key, blocking=True, before_transition=False):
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
    with _CONDITION:
        item = _find(execution)
        if item is None:
            raise OperationSettlementFenced("settlement_responsibility_missing")
        if item.released or item._release_inflight:
            raise OperationSettlementConflict("settlement_release_already_started")
        for old in item._cleanups:
            if old.key == key:
                if (old.handle is cleanup and old.blocking == bool(blocking)
                        and old.before_transition == before_transition):
                    return cleanup
                raise OperationSettlementConflict("settlement_cleanup_conflict")
        if before_transition and item._receipt is not None:
            raise OperationSettlementConflict("settlement_transition_already_confirmed")
        item._cleanups.append(_Cleanup(cleanup, key, bool(blocking), before_transition))
        _update_admission()
        _CONDITION.notify_all()
        return cleanup


def _attempt_deadline():
    candidate = time.monotonic() + _ATTEMPT_SECONDS
    return min(candidate, _DEADLINE) if _DEADLINE is not None else candidate


@contextmanager
def _operation_deadline(deadline=None):
    """按实际调用登记截止时间，允许其他线程在 I/O 未返回时观察。"""
    token = object()
    with _LOCK:
        if deadline is None:
            deadline = _attempt_deadline()
        _OPERATION_DEADLINES[token] = deadline
    try:
        yield deadline
    finally:
        with _LOCK:
            del _OPERATION_DEADLINES[token]


def _overdue_operation():
    """调用方持有登记锁，同时检查各线程当前执行的结算操作。"""
    now = time.monotonic()
    return any(deadline <= now for deadline in _OPERATION_DEADLINES.values())


def _remember_domain(domain):
    domain_id = str(domain.domain_id)
    prior = _DOMAINS.get(domain_id)
    if prior is not None and prior != domain:
        raise OperationSettlementConflict("settlement_domain_identity_conflict")
    if prior is None and len(_DOMAINS) >= _MAX_DOMAINS:
        raise OperationSettlementPending("settlement_domain_capacity")
    _DOMAINS[domain_id] = domain


_PERMANENT_CODES = frozenset({
    "settlement_storage_permission_denied", "settlement_storage_authentication_failed",
    "settlement_storage_sqlstate_unknown", "operation_settlement_fenced", "operation_settlement_conflict",
})


def _failure(item, exc):
    # Error strings can contain a DSN, SQL parameters, tokens or remote data.
    if isinstance(exc, OperationSettlementConflict):
        item.error_code = exc.code
        item._reconcile_required = True
    elif isinstance(exc, OperationSettlementFenced):
        item.error_code = exc.code
        item._reconcile_required = True
    else:
        item.error_code, permanent = classify_failure(exc)
        item._blocked_error = item.error_code if permanent else ""
    item.attempts += 1
    item.next_attempt = time.monotonic() + min(5.0, 0.05 * 2 ** min(item.attempts, 7))


def _check_integrity():
    """Independent bounded membership evidence never reconstructs ownership."""
    global _REGISTRY_ERROR
    actual = {key for key, item in _REGISTRY.items() if not item.released}
    if actual != _EXPECTED:
        _REGISTRY_ERROR = "settlement_registry_missing"
    if _REGISTRY_ERROR and _ADMISSION is not None:
        _ADMISSION.block("settlement_registry_missing")
    return not _REGISTRY_ERROR


def _check_carrier_health():
    """Retain a managed carrier's lost verification without adopting its work."""
    global _CARRIER_ERROR
    alive = _THREAD is not None and _THREAD.is_alive()
    if ((_STARTED or _STOP_WITH_PENDING) and not alive
            and (not _STOP or not _local_work_idle() or _shutdown_blocking_scans())):
        _CARRIER_ERROR = "settlement_carrier_unavailable"
    if _CARRIER_ERROR and _ADMISSION is not None:
        _ADMISSION.block("settlement_carrier_unavailable")
    return not _CARRIER_ERROR


def _submit_once(item):
    return settlement_transitions._submit_once(_OWNER, item)


def settle(execution, intent, submit):
    return settlement_transitions.settle(_OWNER, execution, intent, submit)


def cleanup_handoff_ready(ticket):
    """Prove local ownership transfer for this exact persisted obligation."""
    return settlement_cleanup.cleanup_handoff_ready(_OWNER, ticket)


def _has_authority(item):
    return item._receipt is not None or item._disposition is not None


def superseded_handoff_ready(origin):
    """Prove actors stopped while leaving final-token authority to storage."""
    return settlement_cleanup.superseded_handoff_ready(_OWNER, origin)


def _run_cleanups(item, *, before_transition):
    return settlement_cleanup._run_cleanups(_OWNER, item, before_transition=before_transition)


def release_eligible(execution):
    return settlement_cleanup.release_eligible(_OWNER, execution)


def request_release(execution, *, reason='worker_exit'):
    return settlement_cleanup.request_release(_OWNER, execution, reason=reason)


def _release_execution(execution, reason, deadline):
    # This adapter invokes only the gated local permit repository path.
    from .concurrency import release_execution
    return release_execution(execution, reason=reason, deadline=deadline)


def _call_cleanup(method, receipt=None):
    return settlement_cleanup._call_cleanup(_OWNER, method, receipt)


def _join_lease(lease):
    return settlement_cleanup._join_lease(_OWNER, lease)


def _reconcile_once(item):
    return settlement_transitions._reconcile_once(_OWNER, item)


def _progress(item):
    return settlement_cleanup._progress(_OWNER, item)


def active_counts():
    with _LOCK:
        valid = _check_integrity()
        carrier_valid = _check_carrier_health()
        owned = [item for item in _REGISTRY.values() if not item.released]
        counts = count_owned_responsibilities(
            owned, has_authority=_has_authority, precleanup_pending=_precleanup_pending,
            resources_pending=_resources_pending,
        )
        counts["compensation_inflight"] += _SCAN_INFLIGHT
        counts["unverified_scan_pending"] = _blocking_scans()
        counts["registered"] = max(len(owned), len(_EXPECTED), int(not valid), int(not carrier_valid))
        return counts


def drain_counts():
    """Report shutdown obligations while retaining normal scan readiness facts."""
    with _LOCK:
        counts = active_counts()
        counts["unverified_scan_pending"] = _shutdown_blocking_scans()
        counts["registered"] += _RESERVATIONS
        return counts


def runtime_status():
    with _LOCK:
        counts = active_counts()
        overdue = _overdue_operation()
        if overdue and _ADMISSION is not None:
            # 采样可立即阻止新领取，恢复由处理完本次 I/O 结果的路径发布。
            _ADMISSION.block("settlement")
        alive = bool(_THREAD is not None and _THREAD.is_alive())
        errors = runtime_error_codes(
            _REGISTRY.values(), carrier_error=_CARRIER_ERROR, registry_error=_REGISTRY_ERROR,
            scan_blocked=_SCAN_BLOCKED, scan_error=_SCAN_ERROR, overdue=overdue,
        )
        oldest = max((time.monotonic() - item.created_at for item in _REGISTRY.values()
                      if not item.released), default=0.0)
        for domain_id in _SCAN_BLOCKED:
            detail = _SCAN_DIAGNOSTICS.get(domain_id, {})
            oldest = max(oldest, float(detail.get("age_seconds", 0.0))
                         + max(0.0, time.monotonic() - float(detail.get("observed_at", time.monotonic()))))
        return project_runtime_status(
            _REGISTRY.values(), counts=counts, started=_STARTED, alive=alive, stopping=_STOP,
            errors=errors, oldest_age_seconds=oldest, scan_error=_SCAN_ERROR,
            scan_blocked=_SCAN_BLOCKED, permanent_codes=_PERMANENT_CODES,
        )


def _blocking_scans():
    return sum(_SCAN_DIAGNOSTICS.get(key, {}).get("blocks_permit", True)
               for key in _SCAN_BLOCKED)


def _local_work_idle():
    return (not (_EXPECTED or _RESERVATIONS or _SCAN_INFLIGHT)
            and all(item.released and not item.inflight and not item._release_inflight
                    and not item.callback_active for item in _REGISTRY.values()))


def _owner_blocks_claiming():
    return _ADMISSION is not None and bool(
        {"owner_lost", "owner_probe_paused"}.intersection(_ADMISSION.reasons()))


def _read_only_scan_failures():
    return bool(_SCAN_BLOCKED) and all(
        code == "settlement_storage_unavailable"
        and _SCAN_DIAGNOSTICS.get(key, {}).get("read_only_transient")
        for key, code in _SCAN_BLOCKED.items())


def idle_for_owner_retry():
    """An ownership probe may retry only with locally verifiable idle state."""
    if not _LOCK.acquire(blocking=False):
        return False
    try:
        return (bool(_STARTED and _THREAD is not None and _THREAD.is_alive())
                and not (_STOP or _DEADLINE is not None or _CARRIER_ERROR or _REGISTRY_ERROR)
                and _local_work_idle()
                and (not _SCAN_BLOCKED or _read_only_scan_failures()))
    finally:
        _LOCK.release()


def _shutdown_blocking_scans():
    if (_DEADLINE is not None and not (_REGISTRY_ERROR or _CARRIER_ERROR)
            and _read_only_scan_failures() and _local_work_idle() and _ADMISSION is not None):
        reasons = _ADMISSION.reasons()
        if {"owner_lost", "draining"}.issubset(reasons) and "settlement_registration" not in reasons:
            # The scan never claimed an action. The new owner must still verify
            # storage on startup. Keep the failure and all admission blocks intact.
            return 0
    return _blocking_scans()


def _clear_scan_diagnostic(domain):
    global _SCAN_ERROR
    _SCAN_BLOCKED.pop(domain.domain_id, None)
    _SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
    _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0] if _SCAN_BLOCKED else ""


def _cleanup_failure_result(result):
    if not isinstance(result, Mapping):
        return None
    candidates = [row for row in result.get("diagnostics", ()) if isinstance(row, Mapping)]
    if result.get("error_code") or result.get("state") == "claim_lost":
        candidates.insert(0, result)
    return max(candidates, key=lambda row: (
        bool(row.get("blocks_permit", True)), bool(row.get("blocked"))), default=None)


def _record_cleanup_result(domain, result, *, scoped=False):
    """Consume safe repository outcomes under the registry lock."""
    global _SCAN_ERROR
    result = _cleanup_failure_result(result)
    if result is None:
        return False
    code = result.get("error_code")
    if code not in _PERMANENT_CODES | {"settlement_storage_unavailable", "settlement_cleanup_waiting"}:
        code = "settlement_storage_unavailable"
    known = _SCAN_DIAGNOSTICS.get(domain.domain_id, {})
    prior_identity = known.get("identity") or {}
    identity = result.get("identity") or {}
    same_owner = (prior_identity.get("permit_id") == identity.get("permit_id")
                  and prior_identity.get("execution_id") == identity.get("execution_id"))
    if scoped and (known.get("requires_domain_scan") or (
            known.get("durable") and known.get("blocks_permit", True)
            and (not same_owner or not prior_identity.get("permit_id")))):
        # An owned call sees only its original permit/execution. It cannot
        # verify an incomplete domain scan or replace another permit's record.
        _update_admission()
        return True
    _SCAN_BLOCKED[domain.domain_id] = code
    _SCAN_DIAGNOSTICS[domain.domain_id] = {
        "blocks_permit": bool(result.get("blocks_permit", True)),
        "age_seconds": max(0.0, float(result.get("age_seconds") or 0.0)),
        "observed_at": time.monotonic(),
        "durable": True,
        "identity": dict(result.get("identity") or {}),
    }
    _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0]
    _SCAN_FAILURES[domain.domain_id] = _SCAN_FAILURES.get(domain.domain_id, 0) + 1
    delay = min(5.0, max(.05, float(result.get("retry_after_seconds") or .2)))
    _SCAN_NEXT[domain.domain_id] = time.monotonic() + delay
    _update_admission()
    return True


def retry_cleanup(*, domain, identity):
    """Maintenance/same-intent entry: retry only one persisted original action."""
    global _SCAN_ERROR, _SCAN_INFLIGHT
    with _CONDITION:
        if (_STOP or _DEADLINE is not None or not _STARTED or _THREAD is None
                or not _THREAD.is_alive() or not _check_carrier_health()
                or _owner_blocks_claiming()
                or (_ADMISSION is not None and "draining" in _ADMISSION.reasons())):
            raise OperationSettlementFenced("cleanup_retry_runtime_unavailable")
        _remember_domain(domain)
        _SCAN_INFLIGHT += 1
    try:
        from core.storage.operations import settlements
        with _operation_deadline() as deadline:
            result = settlements.retry_cleanup(domain=domain, identity=identity, deadline=deadline)
        with _operation_deadline() as deadline:
            diagnostics = settlements.cleanup_diagnostics(domain=domain, deadline=deadline)
        with _CONDITION:
            if _SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("requires_domain_scan"):
                # Retrying an exact job cannot prove the rest of the domain.
                # Wake the carrier if scanner access is available.
                _SCAN_NEXT[domain.domain_id] = 0.0
                return result
            remaining = _cleanup_failure_result({"diagnostics": diagnostics})
            _SCAN_BLOCKED.pop(domain.domain_id, None)
            _SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
            if not _record_cleanup_result(domain, remaining):
                _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0] if _SCAN_BLOCKED else ""
                _SCAN_FAILURES[domain.domain_id] = 0
                _SCAN_NEXT[domain.domain_id] = 0.0
        return result
    finally:
        with _CONDITION:
            _SCAN_INFLIGHT -= 1
            _update_admission()
            _CONDITION.notify_all()


def _scan_domains():
    global _SCAN_INFLIGHT, _SCAN_ERROR
    with _CONDITION:
        if _STOP or _owner_blocks_claiming():
            return
        domains = list(_DOMAINS.values())
    for domain in domains:
        with _CONDITION:
            if _STOP or _owner_blocks_claiming():
                return
            if _SCAN_NEXT.get(domain.domain_id, 0.0) > time.monotonic():
                continue
            if (_SCAN_BLOCKED.get(domain.domain_id) in _PERMANENT_CODES
                    and (not _SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("durable")
                         or _SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("scan_failed_permanently"))):
                continue
            check_unfinished = _SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("requires_domain_scan")
            _SCAN_INFLIGHT += 1
        try:
            from core.storage.operations import settlements
            with _operation_deadline() as deadline:
                result = settlements.run_cleanup_once(domain=domain, deadline=deadline)
                if check_unfinished and settlements.has_unfinished_blocking_cleanup(domain=domain, deadline=deadline):
                    # 有限扫描可能跳过尚未到期的认领或等待重试的清理任务。
                    raise OperationSettlementPending("settlement_cleanup_scan_still_unverified")
            with _LOCK:
                if not _record_cleanup_result(domain, result):
                    _SCAN_BLOCKED.pop(domain.domain_id, None)
                    _SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
                    _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0] if _SCAN_BLOCKED else ""
                    _SCAN_FAILURES[domain.domain_id] = 0
                    _SCAN_NEXT[domain.domain_id] = time.monotonic() + 0.2
                    _update_admission()
        except Exception as exc:
            with _LOCK:
                code, permanent = classify_failure(exc)
                known = _SCAN_DIAGNOSTICS.get(domain.domain_id, {})
                read_only = isinstance(exc, CleanupDiagnosticReadUnavailable)
                if read_only and exc.diagnostics:
                    observed = _cleanup_failure_result({"diagnostics": exc.diagnostics})
                    if ((domain.domain_id not in _SCAN_BLOCKED or known.get("read_only_transient"))
                            and observed and observed.get("blocks_permit", True)):
                        _record_cleanup_result(domain, observed)
                        known = _SCAN_DIAGNOSTICS[domain.domain_id]
                    _SCAN_BLOCKED.setdefault(domain.domain_id, code)
                    known.pop("read_only_transient", None)
                    known.update(requires_domain_scan=True, blocks_permit=True)
                    _SCAN_DIAGNOSTICS[domain.domain_id] = known
                elif read_only and domain.domain_id in _SCAN_BLOCKED:
                    # A new read failure cannot erase a previous uncertain
                    # mutation or a known permanent/durable obligation.
                    pass
                elif not known.get("durable") or domain.domain_id not in _SCAN_BLOCKED:
                    _SCAN_BLOCKED[domain.domain_id] = code
                    if read_only:
                        _SCAN_DIAGNOSTICS[domain.domain_id] = {"read_only_transient": True}
                    elif not permanent or known.get("requires_domain_scan"):
                        _SCAN_DIAGNOSTICS[domain.domain_id] = {"requires_domain_scan": True}
                    else:
                        _SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
                elif permanent:
                    _SCAN_BLOCKED[domain.domain_id] = code
                    known.update(scan_failed_permanently=True, requires_domain_scan=True, blocks_permit=True)
                else:
                    known["requires_domain_scan"] = True
                    known["blocks_permit"] = True
                # A transport failure cannot erase a known foreign durable
                # blocker. Owned scoped success proves only its own work.
                _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0]
                _update_admission()
                failures = _SCAN_FAILURES.get(domain.domain_id, 0) + 1
                _SCAN_FAILURES[domain.domain_id] = failures
                _SCAN_NEXT[domain.domain_id] = time.monotonic() + min(5.0, 0.1 * 2 ** min(failures, 6))
        finally:
            with _CONDITION:
                _SCAN_INFLIGHT -= 1
                _CONDITION.notify_all()


def _run():
    while True:
        with _CONDITION:
            if _STOP:
                return
            _check_integrity()
            items = list(_REGISTRY.values())
        for item in items:
            with _LOCK:
                if _STOP:
                    return
            _progress(item)
        _scan_domains()
        with _CONDITION:
            _CONDITION.wait(0.05)


def _domain_rearm_allowed(domain, admission):
    if domain is None or domain.domain_id not in _SCAN_BLOCKED:
        return True
    gates = [gate for gate in (_ADMISSION, admission) if gate is not None]
    lifecycle_blocked = any({"draining", "owner_lost", "owner_probe_paused"}.intersection(gate.reasons())
                            for gate in gates)
    return bool(not _STOP and _THREAD is not None and _THREAD.is_alive() and not lifecycle_blocked)


def start_runtime(*, domain=None, admission=None):
    global _THREAD, _STOP, _STARTED, _DEADLINE, _ADMISSION, _SCAN_ERROR
    with _CONDITION:
        if not _check_carrier_health() or not _domain_rearm_allowed(domain, admission):
            return False
    if domain is not None:
        try:
            # Startup is the only capability probe. Status never opens a
            # database connection or treats absence as an upgrade invitation.
            from core.storage.operations import settlements
            with _operation_deadline(time.monotonic() + _ATTEMPT_SECONDS) as deadline:
                settlements.verify_domain(domain, deadline=deadline)
        except Exception:
            if admission is not None:
                admission.block("settlement_version")
            with _LOCK:
                _update_admission()
            raise
    with _CONDITION:
        if not _check_carrier_health() or not _domain_rearm_allowed(domain, admission):
            return False
        if _STOP and _STOP_WITH_PENDING and (any(not item.released for item in _REGISTRY.values())
                                            or _SCAN_BLOCKED or _SCAN_INFLIGHT):
            return False
        if domain is not None:
            _remember_domain(domain)
            detail = _SCAN_DIAGNOSTICS.get(domain.domain_id, {})
            if detail.get("requires_domain_scan"):
                if _SCAN_BLOCKED.get(domain.domain_id) in _PERMANENT_CODES:
                    # Verification may restore access to the scanner. Preserve
                    # the block while a fresh scan verifies unfinished work.
                    _SCAN_BLOCKED[domain.domain_id] = "settlement_storage_unavailable"
                    detail.pop("scan_failed_permanently", None)
                    _SCAN_ERROR = sorted(set(_SCAN_BLOCKED.values()))[0]
                    _SCAN_NEXT[domain.domain_id] = 0.0
            elif not detail.get("durable"):
                # A capability probe repairs scanner access, not an original
                # persisted action. Keep that action's error/count/due gate
                # until its exact retry or authoritative completion.
                _SCAN_BLOCKED.pop(domain.domain_id, None)
                _SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
        if _THREAD is not None and _THREAD.is_alive():
            if _STOP:
                return False
            if admission is not None:
                _ADMISSION = admission
            _update_admission()
            return True
        if _STOP_WITH_PENDING and any(not item.released for item in _REGISTRY.values()):
            # Restarting an incomplete stop would silently grant a new budget
            # and revive a carrier whose lifecycle owner is shutting down.
            return False
        _STOP = False
        _STARTED = True
        _DEADLINE = None
        _ADMISSION = admission
        _THREAD = threading.Thread(target=_run, name="operation-settlement", daemon=True)
        _THREAD.start()
        _update_admission()
        return True


def _install_deadline(deadline):
    global _DEADLINE
    _DEADLINE = float(deadline) if _DEADLINE is None else min(_DEADLINE, float(deadline))
    return _DEADLINE


def begin_shutdown(deadline):
    """Publish the original shared budget without waiting for ongoing I/O."""
    with _CONDITION:
        effective = _install_deadline(deadline)
        _CONDITION.notify_all()
        return effective


def end_shutdown(deadline):
    """Lift only a completed drain's background-attempt restriction.

    The lifecycle manager retains its original stop deadline. This does not
    start a carrier, reopen admission, clear fenced evidence or grant another
    stop call a fresh budget; it lets still-owned exact compensation continue
    after the caller truthfully returned stop_incomplete.
    """
    global _DEADLINE
    with _CONDITION:
        if (_DEADLINE != float(deadline) or _STOP
                or _THREAD is None or not _THREAD.is_alive()):
            return False
        _DEADLINE = None
        _CONDITION.notify_all()
        return True


def begin_finalization(deadline):
    """Enter only an explicit retained-resource finalization phase.

    ManagedRuntime validates stop_incomplete before invoking this separate
    operation. A stopped carrier remains stopped: a fresh budget can join its
    actual thread, but cannot revive it or admit business.
    """
    global _DEADLINE
    with _CONDITION:
        _DEADLINE = float(deadline)
        _CONDITION.notify_all()
        return _DEADLINE


def drain_runtime(deadline):
    with _CONDITION:
        effective = _install_deadline(deadline)
        _CONDITION.notify_all()
        while (not _check_integrity() or not _check_carrier_health()
               or not _local_work_idle() or _shutdown_blocking_scans()):
            remaining = effective - time.monotonic()
            if remaining <= 0:
                counts = drain_counts()
                scans_in_flight = _SCAN_INFLIGHT
                scan_source = ("read_only_transient" if _read_only_scan_failures() else
                               "durable_or_unverified" if _SCAN_BLOCKED else "none")
                break
            _CONDITION.wait(min(remaining, 0.05))
        else:
            return True
    logger.warning(
        "结算排空超时：registered=%d callbacks=%d in_flight=%d scans_in_flight=%d "
        "scan_pending=%d scan_source=%s",
        counts["registered"], counts["callback_active"], counts["compensation_inflight"],
        scans_in_flight, counts["unverified_scan_pending"], scan_source,
    )
    return False


def stop_runtime(deadline):
    global _STOP, _STARTED, _STOP_WITH_PENDING
    with _CONDITION:
        _check_carrier_health()
        effective = _install_deadline(deadline)
        _STOP = True
        valid = _check_integrity()
        _STOP_WITH_PENDING = bool(not valid or _shutdown_blocking_scans()
                                  or not _local_work_idle())
        _CONDITION.notify_all()
        thread = _THREAD
    if thread is not None and thread is not threading.current_thread():
        thread.join(max(0.0, effective - time.monotonic()))
    with _LOCK:
        joined = thread is None or not thread.is_alive()
        if joined:
            _STARTED = False
        return (joined and valid and _check_integrity() and _local_work_idle()
                and not _shutdown_blocking_scans() and _check_carrier_health())
