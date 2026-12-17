"""推进结算线程、报告当前责任，管理启停的共享截止时间。"""
from __future__ import annotations

from contextlib import contextmanager
from . import handoff_batch_runtime, settlement_workers


def _attempt_deadline(owner):
    candidate = owner.time.monotonic() + owner._ATTEMPT_SECONDS
    return min(candidate, owner._DEADLINE) if owner._DEADLINE is not None else candidate


@contextmanager
def _operation_deadline(owner, deadline=None):
    """按实际调用登记截止时间，允许其他线程在 I/O 未返回时观察。"""
    token = object()
    with owner._LOCK:
        deadline = owner._attempt_deadline() if deadline is None else min(
            owner._attempt_deadline(), float(deadline))
        owner._OPERATION_DEADLINES[token] = deadline
    try:
        yield deadline
    finally:
        with owner._LOCK:
            del owner._OPERATION_DEADLINES[token]


def _overdue_operation(owner):
    """调用方持有登记锁，同时检查各线程当前执行的结算操作。"""
    now = owner.time.monotonic()
    return any(deadline <= now for deadline in owner._OPERATION_DEADLINES.values())


def _check_carrier_health(owner):
    """Retain a managed carrier's lost verification without adopting its work."""
    alive = (owner._THREAD is not None and owner._THREAD.is_alive()) or (
        owner._STOP and settlement_workers.alive(owner))
    if ((owner._STARTED or owner._STOP_WITH_PENDING) and not alive
            and (not owner._STOP or not owner._local_work_idle() or owner._shutdown_blocking_scans())):
        owner._CARRIER_ERROR = "settlement_carrier_unavailable"
    if owner._CARRIER_ERROR and owner._ADMISSION is not None:
        owner._ADMISSION.block("settlement_carrier_unavailable")
    return not owner._CARRIER_ERROR


def active_counts(owner):
    with owner._LOCK:
        valid = owner._check_integrity()
        carrier_valid = owner._check_carrier_health()
        owned = [item for item in owner._REGISTRY.values() if not item.released]
        counts = owner.count_owned_responsibilities(
            owned, has_authority=owner._has_authority, precleanup_pending=owner._precleanup_pending,
            resources_pending=owner._resources_pending,
        )
        counts["compensation_inflight"] += owner._SCAN_INFLIGHT
        counts["compensation_inflight"] += settlement_workers.queued(owner)
        handoffs = handoff_batch_runtime.pending(owner)
        counts["compensation_inflight"] = max(counts["compensation_inflight"], handoffs)
        counts["unverified_scan_pending"] = owner._blocking_scans()
        counts["registered"] = max(len(owned), len(owner._EXPECTED), handoffs, int(not valid), int(not carrier_valid))
        return counts


def drain_counts(owner):
    """Report shutdown obligations while retaining normal scan readiness facts."""
    with owner._LOCK:
        counts = owner.active_counts()
        counts["unverified_scan_pending"] = owner._shutdown_blocking_scans()
        counts["registered"] += owner._RESERVATIONS
        return counts


def runtime_status(owner):
    with owner._LOCK:
        counts = owner.active_counts()
        overdue = owner._overdue_operation()
        if overdue and owner._ADMISSION is not None:
            # 采样可立即阻止新领取，恢复由处理完本次 I/O 结果的路径发布。
            owner._ADMISSION.block("settlement")
        alive = bool(owner._THREAD is not None and owner._THREAD.is_alive())
        errors = owner.runtime_error_codes(
            owner._REGISTRY.values(), carrier_error=owner._CARRIER_ERROR, registry_error=owner._REGISTRY_ERROR,
            scan_blocked=owner._SCAN_BLOCKED, scan_error=owner._SCAN_ERROR, overdue=overdue,
            scan_diagnostics=owner._SCAN_DIAGNOSTICS,
        )
        oldest = max((owner.time.monotonic() - item.created_at for item in owner._REGISTRY.values()
                      if not item.released), default=0.0)
        for domain_id in owner._SCAN_BLOCKED:
            detail = owner._SCAN_DIAGNOSTICS.get(domain_id, {})
            oldest = max(
                oldest, float(detail.get("age_seconds", 0.0)) + max(
                    0.0, owner.time.monotonic() - float(detail.get("observed_at", owner.time.monotonic())),
                ),
            )
        return owner.project_runtime_status(
            owner._REGISTRY.values(), counts=counts, started=owner._STARTED, alive=alive, stopping=owner._STOP,
            errors=errors, oldest_age_seconds=oldest, scan_error=owner._SCAN_ERROR,
            scan_blocked=owner._SCAN_BLOCKED, permanent_codes=owner._PERMANENT_CODES,
        )


def _owner_blocks_claiming(owner):
    return owner._ADMISSION is not None and bool(
        {"owner_lost", "owner_probe_paused"}.intersection(owner._ADMISSION.reasons()))


def idle_for_owner_retry(owner):
    """An ownership probe may retry only with locally verifiable idle state."""
    if not owner._LOCK.acquire(blocking=False):
        return False
    try:
        return (bool(owner._STARTED and owner._THREAD is not None and owner._THREAD.is_alive())
                and not (owner._STOP or owner._DEADLINE is not None
                         or owner._CARRIER_ERROR or owner._REGISTRY_ERROR)
                and owner._local_work_idle()
                and (not owner._SCAN_BLOCKED or owner._read_only_scan_failures()))
    finally:
        owner._LOCK.release()


def _run(owner):
    while True:
        with owner._CONDITION:
            if owner._STOP:
                return
            owner._check_integrity()
            items = list(owner._REGISTRY.values())
        for item in items:
            with owner._LOCK:
                if owner._STOP:
                    return
            if not settlement_workers.dispatch(owner, item):
                owner._progress(item)
        owner._scan_domains()
        with owner._CONDITION:
            owner._CONDITION.wait(0.05)


def _domain_rearm_allowed(owner, domain, admission):
    if domain is None or domain.domain_id not in owner._SCAN_BLOCKED:
        return True
    gates = [gate for gate in (owner._ADMISSION, admission) if gate is not None]
    lifecycle_blocked = any({"draining", "owner_lost", "owner_probe_paused"}.intersection(gate.reasons())
                            for gate in gates)
    return bool(not owner._STOP and owner._THREAD is not None
                and owner._THREAD.is_alive() and not lifecycle_blocked)


def start_runtime(owner, *, domain=None, admission=None):
    with owner._CONDITION:
        if not owner._check_carrier_health() or not owner._domain_rearm_allowed(domain, admission):
            return False
    if domain is not None:
        try:
            # Startup is the only capability probe. Status never opens a
            # database connection or treats absence as an upgrade invitation.
            from core.storage.operations import settlements
            with owner._operation_deadline(owner.time.monotonic() + owner._ATTEMPT_SECONDS) as deadline:
                settlements.verify_domain(domain, deadline=deadline)
        except Exception:
            if admission is not None:
                admission.block("settlement_version")
            with owner._LOCK:
                owner._update_admission()
            raise
    with owner._CONDITION:
        if not owner._check_carrier_health() or not owner._domain_rearm_allowed(domain, admission):
            return False
        if owner._STOP and owner._STOP_WITH_PENDING and (
            any(not item.released for item in owner._REGISTRY.values()) or owner._SCAN_BLOCKED or owner._SCAN_INFLIGHT
        ):
            return False
        if domain is not None:
            owner._remember_domain(domain)
            detail = owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {})
            if detail.get("requires_domain_scan"):
                if owner._SCAN_BLOCKED.get(domain.domain_id) in owner._PERMANENT_CODES:
                    # Verification may restore access to the scanner. Preserve
                    # the block while a fresh scan verifies unfinished work.
                    owner._SCAN_BLOCKED[domain.domain_id] = "settlement_storage_unavailable"
                    detail.pop("scan_failed_permanently", None)
                    owner._SCAN_ERROR = sorted(set(owner._SCAN_BLOCKED.values()))[0]
                    owner._SCAN_NEXT[domain.domain_id] = 0.0
            elif not detail.get("durable"):
                # A capability probe repairs scanner access, not an original
                # persisted action. Keep that action's error/count/due gate
                # until its exact retry or authoritative completion.
                owner._SCAN_BLOCKED.pop(domain.domain_id, None)
                owner._SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
        if owner._THREAD is not None and owner._THREAD.is_alive():
            if owner._STOP:
                return False
            if admission is not None:
                owner._ADMISSION = admission
            owner._update_admission()
            return True
        if owner._STOP_WITH_PENDING and any(not item.released for item in owner._REGISTRY.values()):
            # Restarting an incomplete stop would silently grant a new budget
            # and revive a carrier whose lifecycle owner is shutting down.
            return False
        if not handoff_batch_runtime.initialize(owner) or not settlement_workers.start(owner):
            return False
        owner._STOP = False
        owner._STARTED = True
        owner._DEADLINE = None
        owner._ADMISSION = admission
        owner._THREAD = owner.threading.Thread(target=owner._run, name="operation-settlement", daemon=True)
        owner._THREAD.start()
        owner._update_admission()
        return True


def _install_deadline(owner, deadline):
    return handoff_batch_runtime.install_deadline(owner, deadline)


def begin_shutdown(owner, deadline):
    """Publish the original shared budget without waiting for ongoing I/O."""
    return handoff_batch_runtime.begin_shutdown(owner, deadline)


def end_shutdown(owner, deadline):
    """Lift only a completed drain's background-attempt restriction.

    The lifecycle manager retains its original stop deadline. This does not
    start a carrier, reopen admission, clear fenced evidence or grant another
    stop call a fresh budget; it lets still-owned exact compensation continue
    after the caller truthfully returned stop_incomplete.
    """
    return handoff_batch_runtime.end_shutdown(owner, deadline)


def begin_finalization(owner, deadline):
    """Enter only an explicit retained-resource finalization phase.

    ManagedRuntime validates stop_incomplete before invoking this separate
    operation. A stopped carrier remains stopped: a fresh budget can join its
    actual thread, but cannot revive it or admit business.
    """
    return handoff_batch_runtime.begin_finalization(owner, deadline)


def drain_runtime(owner, deadline):
    with owner._CONDITION:
        effective = owner._install_deadline(deadline)
        owner._CONDITION.notify_all()
        while (not owner._check_integrity() or not owner._check_carrier_health()
               or not owner._local_work_idle() or owner._shutdown_blocking_scans()):
            remaining = effective - owner.time.monotonic()
            if remaining <= 0:
                counts = owner.drain_counts()
                scans_in_flight = owner._SCAN_INFLIGHT
                scan_source = ("read_only_transient" if owner._read_only_scan_failures() else
                               "durable_or_unverified" if owner._SCAN_BLOCKED else "none")
                break
            owner._CONDITION.wait(min(remaining, 0.05))
        else:
            return True
    owner.logger.warning(
        "结算排空超时：registered=%d callbacks=%d in_flight=%d scans_in_flight=%d "
        "scan_pending=%d scan_source=%s",
        counts["registered"], counts["callback_active"], counts["compensation_inflight"],
        scans_in_flight, counts["unverified_scan_pending"], scan_source,
    )
    return False


def stop_runtime(owner, deadline):
    with owner._CONDITION:
        owner._check_carrier_health()
        effective = owner._install_deadline(deadline)
        owner._STOP = True
        handoff_batch_runtime.stop(owner, effective)
        valid = owner._check_integrity()
        owner._STOP_WITH_PENDING = bool(not valid or owner._shutdown_blocking_scans()
                                  or not owner._local_work_idle())
        owner._CONDITION.notify_all()
        thread = owner._THREAD
    if thread is not None and thread is not owner.threading.current_thread():
        thread.join(max(0.0, effective - owner.time.monotonic()))
    workers_joined = settlement_workers.stop(owner, effective)
    with owner._LOCK:
        joined = (thread is None or not thread.is_alive()) and workers_joined
        if joined:
            owner._STARTED = False
        return (joined and valid and owner._check_integrity() and owner._local_work_idle()
                and not owner._shutdown_blocking_scans() and owner._check_carrier_health())
