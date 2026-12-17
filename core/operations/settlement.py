"""结算协调器入口，持有执行责任、扫描状态及其唯一运行锁。"""
from __future__ import annotations

from core.storage.operations.admission_work import AdmissionWork

from collections.abc import Mapping as Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from functools import partial
import inspect as inspect
import logging
import sys
import threading
import time
from types import SimpleNamespace as SimpleNamespace

from . import settlement_admission, settlement_cleanup, settlement_lifecycle
from . import settlement_registry, settlement_scan, settlement_transitions
from . import handoff_batch_runtime, settlement_reservation
from .settlement_contracts import (
    CleanupDiagnosticReadUnavailable as CleanupDiagnosticReadUnavailable,
    OperationSettlementConflict as OperationSettlementConflict,
    OperationSettlementFenced as OperationSettlementFenced,
    OperationSettlementPending as OperationSettlementPending,
    SettlementIntent as SettlementIntent,
    _freeze as _freeze,
    classify_failure as classify_failure,
    same_intent as same_intent,
    thaw as thaw,
)
from .settlement_registry import ExecutionResponsibility as ExecutionResponsibility, _Cleanup as _Cleanup
from .settlement_resource_evidence import (
    _lease_confirmed as _lease_confirmed,
    _confirmed as _confirmed,
    _cleanup_confirmed as _cleanup_confirmed,
    _resources_pending as _resources_pending,
    _precleanup_pending as _precleanup_pending,
)
from .settlement_status import (
    count_owned_responsibilities as count_owned_responsibilities,
    project_runtime_status as project_runtime_status,
    runtime_error_codes as runtime_error_codes,
)

logger = logging.getLogger(__name__)
# 步骤实现共享原状态，并动态使用这里可替换的边界。
_OWNER = sys.modules[__name__]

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
_CLEANUP_POOL = None
_CLEANUP_FUTURES = {}
_CLEANUP_STOPPING = False
_HANDOFF_BATCH_STATE = None
_STOP = False
_STOP_WITH_PENDING = False
_STARTED = False
_DEADLINE: float | None = None
_ADMISSION = None
_MAX_RESPONSIBILITIES = 4096
_ATTEMPT_SECONDS = 5.0
_OPERATION_DEADLINES: dict[object, float] = {}
_RESERVATIONS = 0
_RESERVATION: ContextVar[settlement_reservation._Reservation | None] = ContextVar(
    "settlement_admission_reservation", default=None)


_PERMANENT_CODES = frozenset({
    "settlement_storage_permission_denied", "settlement_storage_authentication_failed",
    "settlement_storage_sqlstate_unknown", "operation_settlement_fenced", "operation_settlement_conflict",
})


_key = settlement_registry._key
_find = partial(settlement_registry._find, _OWNER)
_failure = partial(settlement_registry._failure, _OWNER)
_check_integrity = partial(settlement_registry._check_integrity, _OWNER)
_has_authority = settlement_registry._has_authority
_local_work_idle = partial(settlement_registry._local_work_idle, _OWNER)

_attempt_deadline = partial(settlement_lifecycle._attempt_deadline, _OWNER)
_overdue_operation = partial(settlement_lifecycle._overdue_operation, _OWNER)
_check_carrier_health = partial(settlement_lifecycle._check_carrier_health, _OWNER)
_owner_blocks_claiming = partial(settlement_lifecycle._owner_blocks_claiming, _OWNER)
_domain_rearm_allowed = partial(settlement_lifecycle._domain_rearm_allowed, _OWNER)
_install_deadline = partial(settlement_lifecycle._install_deadline, _OWNER)

_remember_domain = partial(settlement_scan._remember_domain, _OWNER)
_blocking_scans = partial(settlement_scan._blocking_scans, _OWNER)
_read_only_scan_failures = partial(settlement_scan._read_only_scan_failures, _OWNER)
_shutdown_blocking_scans = partial(settlement_scan._shutdown_blocking_scans, _OWNER)
_clear_scan_diagnostic = partial(settlement_scan._clear_scan_diagnostic, _OWNER)
_cleanup_failure_result = settlement_scan._cleanup_failure_result
_record_cleanup_result = partial(settlement_scan._record_cleanup_result, _OWNER)
_scan_domains = partial(settlement_scan._scan_domains, _OWNER)

_submit_once = partial(settlement_transitions._submit_once, _OWNER)
_reconcile_once = partial(settlement_transitions._reconcile_once, _OWNER)
_run_cleanups = partial(settlement_cleanup._run_cleanups, _OWNER)
_call_cleanup = partial(settlement_cleanup._call_cleanup, _OWNER)
_join_lease = partial(settlement_cleanup._join_lease, _OWNER)
_progress = partial(settlement_cleanup._progress, _OWNER)

_pending_tails = partial(settlement_admission._pending_tails, _OWNER)
_cleanup_account_local = partial(settlement_admission._cleanup_account_local, _OWNER)
_local_account_scope = partial(settlement_admission._local_account_scope, _OWNER)
_scope_is_proven = partial(settlement_admission._scope_is_proven, _OWNER)
_scope_in_storage = partial(settlement_admission._scope_in_storage, _OWNER)
_update_admission = partial(settlement_admission._update_admission, _OWNER)
_candidate_scope = settlement_admission._candidate_scope
_candidate_fits = partial(settlement_admission._candidate_fits, _OWNER)
_claim_healthy = partial(settlement_admission._claim_healthy, _OWNER)


def responsibility(execution):
    return settlement_registry.responsibility(_OWNER, execution)


def register_execution(execution, ticket):
    return settlement_registry.register_execution(_OWNER, execution, ticket)


def callback_started(execution):
    return settlement_registry.callback_started(_OWNER, execution)


def callback_exited(execution):
    return settlement_registry.callback_exited(_OWNER, execution)


def register_lease(execution, lease, *, scope_kind='final'):
    return settlement_registry.register_lease(_OWNER, execution, lease, scope_kind=scope_kind)


def register_cleanup(execution, cleanup, *, key, blocking=True, before_transition=False):
    """Attach one existing, identity-bound local cleanup handle.

    ``cleanup`` is intentionally an object with a ``release`` method rather
    than a callable or serialized work item.  The carrier may invoke only
    this exact handle after callback ownership has ended.
    """
    return settlement_registry.register_cleanup(
        _OWNER, execution, cleanup, key=key, blocking=blocking, before_transition=before_transition,
    )


@contextmanager
def _operation_deadline(deadline=None):
    """按实际调用登记截止时间，允许其他线程在 I/O 未返回时观察。"""
    with settlement_lifecycle._operation_deadline(_OWNER, deadline) as result:
        yield result


def settle(execution, intent, submit, *, deadline=None):
    return settlement_transitions.settle(_OWNER, execution, intent, submit, deadline=deadline)


def cleanup_handoff_ready(ticket):
    """Prove local ownership transfer for this exact persisted obligation."""
    return settlement_cleanup.cleanup_handoff_ready(_OWNER, ticket)


def superseded_handoff_ready(origin):
    """Prove actors stopped while leaving final-token authority to storage."""
    return settlement_cleanup.superseded_handoff_ready(_OWNER, origin)


def release_eligible(execution):
    return settlement_cleanup.release_eligible(_OWNER, execution)


def request_release(execution, *, reason='worker_exit'):
    return settlement_cleanup.request_release(_OWNER, execution, reason=reason)


def _release_execution(execution, reason, deadline, *, handoff=False):
    # This adapter invokes only the gated local permit repository path.
    from .concurrency import release_execution
    return release_execution(execution, reason=reason, deadline=deadline, **({'handoff': True} if handoff else {}))


def active_counts():
    return settlement_lifecycle.active_counts(_OWNER)


def drain_counts():
    """Report shutdown obligations while retaining normal scan readiness facts."""
    return settlement_lifecycle.drain_counts(_OWNER)


def runtime_status():
    return settlement_lifecycle.runtime_status(_OWNER)


def idle_for_owner_retry():
    """An ownership probe may retry only with locally verifiable idle state."""
    return settlement_lifecycle.idle_for_owner_retry(_OWNER)


def retry_cleanup(*, domain, identity):
    """Maintenance/same-intent entry: retry only one persisted original action."""
    return settlement_scan.retry_cleanup(_OWNER, domain=domain, identity=identity)


def _run():
    return settlement_lifecycle._run(_OWNER)


def start_runtime(*, domain=None, admission=None):
    return settlement_lifecycle.start_runtime(_OWNER, domain=domain, admission=admission)


def begin_shutdown(deadline):
    """Publish the original shared budget without waiting for ongoing I/O."""
    return settlement_lifecycle.begin_shutdown(_OWNER, deadline)


def end_shutdown(deadline):
    """Lift only a completed drain's background-attempt restriction.

    The lifecycle manager retains its original stop deadline. This does not
    start a carrier, reopen admission, clear fenced evidence or grant another
    stop call a fresh budget; it lets still-owned exact compensation continue
    after the caller truthfully returned stop_incomplete.
    """
    return settlement_lifecycle.end_shutdown(_OWNER, deadline)


def begin_finalization(deadline):
    """Enter only an explicit retained-resource finalization phase.

    ManagedRuntime validates stop_incomplete before invoking this separate
    operation. A stopped carrier remains stopped: a fresh budget can join its
    actual thread, but cannot revive it or admit business.
    """
    return settlement_lifecycle.begin_finalization(_OWNER, deadline)


def drain_runtime(deadline):
    return settlement_lifecycle.drain_runtime(_OWNER, deadline)


def stop_runtime(deadline):
    return settlement_lifecycle.stop_runtime(_OWNER, deadline)


@contextmanager
def reserve_admission():
    """在持久认领前预留本地结算责任容量。"""
    with settlement_admission.reserve_admission(_OWNER) as result:
        yield result


@contextmanager
def reserve_admissions(count):
    """为内部有界组的持久认领全额预留本地结算责任。"""
    with settlement_reservation.reserve_admissions(_OWNER, count) as result:
        yield result


@contextmanager
def resource_change(run_id, *, domain):
    """资源写入及提交期间撤销旧的账号隔离证据。"""
    with settlement_admission.resource_change(_OWNER, run_id, domain=domain) as result:
        yield result


def claim_scope_may_match(execution_key, scopes, *, claimed=None):
    """调度预筛只读内存；真实认领仍需在事务内核对范围。"""
    return settlement_admission.claim_scope_may_match(_OWNER, execution_key, scopes, claimed=claimed)


def claim_allowed(execution_key, scopes, *, conn: AdmissionWork | None, claimed=None, deadline=None):
    """在认领事务内复核责任和物理资源；查询期间允许原任务继续收尾。"""
    return settlement_admission.claim_allowed(
        _OWNER, execution_key, scopes, conn=conn, claimed=claimed, deadline=deadline)
