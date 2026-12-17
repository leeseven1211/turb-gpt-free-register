"""扫描结算域，记录持久清理证据并重试原义务。"""
from __future__ import annotations

from collections.abc import Mapping

from .settlement_contracts import (
    CleanupDiagnosticReadUnavailable, OperationSettlementConflict, OperationSettlementFenced,
    OperationSettlementPending,
)


def _remember_domain(owner, domain):
    domain_id = str(domain.domain_id)
    prior = owner._DOMAINS.get(domain_id)
    if prior is not None and prior != domain:
        raise OperationSettlementConflict("settlement_domain_identity_conflict")
    if prior is None and len(owner._DOMAINS) >= owner._MAX_DOMAINS:
        raise OperationSettlementPending("settlement_domain_capacity")
    owner._DOMAINS[domain_id] = domain


def _blocking_scans(owner):
    return sum(owner._SCAN_DIAGNOSTICS.get(key, {}).get("blocks_permit", True)
               for key in owner._SCAN_BLOCKED)


def _read_only_scan_failures(owner):
    return bool(owner._SCAN_BLOCKED) and all(
        code == "settlement_storage_unavailable"
        and owner._SCAN_DIAGNOSTICS.get(key, {}).get("read_only_transient")
        for key, code in owner._SCAN_BLOCKED.items())


def _shutdown_blocking_scans(owner):
    if (owner._DEADLINE is not None and not (owner._REGISTRY_ERROR or owner._CARRIER_ERROR)
            and owner._read_only_scan_failures() and owner._local_work_idle() and owner._ADMISSION is not None):
        reasons = owner._ADMISSION.reasons()
        if {"owner_lost", "draining"}.issubset(reasons) and "settlement_registration" not in reasons:
            # The scan never claimed an action. The new owner must still verify
            # storage on startup. Keep the failure and all admission blocks intact.
            return 0
    return owner._blocking_scans()


def _clear_scan_diagnostic(owner, domain):
    owner._SCAN_BLOCKED.pop(domain.domain_id, None)
    owner._SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
    owner._SCAN_ERROR = sorted(set(owner._SCAN_BLOCKED.values()))[0] if owner._SCAN_BLOCKED else ""


def _cleanup_failure_result(result):
    if not isinstance(result, Mapping):
        return None
    candidates = [row for row in result.get("diagnostics", ()) if isinstance(row, Mapping)]
    if result.get("error_code") or result.get("state") == "claim_lost":
        candidates.insert(0, result)
    return max(candidates, key=lambda row: (
        bool(row.get("blocks_permit", True)), bool(row.get("blocked"))), default=None)


def _record_cleanup_result(owner, domain, result, *, scoped=False):
    """Consume safe repository outcomes under the registry lock."""
    result = owner._cleanup_failure_result(result)
    if result is None:
        return False
    code = result.get("error_code")
    if code not in owner._PERMANENT_CODES | {"settlement_storage_unavailable", "settlement_cleanup_waiting"}:
        code = "settlement_storage_unavailable"
    known = owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {})
    prior_identity = known.get("identity") or {}
    identity = result.get("identity") or {}
    same_owner = (prior_identity.get("permit_id") == identity.get("permit_id")
                  and prior_identity.get("execution_id") == identity.get("execution_id"))
    if scoped and (known.get("requires_domain_scan") or (
            known.get("durable") and known.get("blocks_permit", True)
            and (not same_owner or not prior_identity.get("permit_id")))):
        # An owned call sees only its original permit/execution. It cannot
        # verify an incomplete domain scan or replace another permit's record.
        owner._update_admission()
        return True
    owner._SCAN_BLOCKED[domain.domain_id] = code
    owner._SCAN_DIAGNOSTICS[domain.domain_id] = {
        "blocks_permit": bool(result.get("blocks_permit", True)),
        "age_seconds": max(0.0, float(result.get("age_seconds") or 0.0)),
        "observed_at": owner.time.monotonic(),
        "durable": True,
        "identity": dict(result.get("identity") or {}),
    }
    owner._SCAN_ERROR = sorted(set(owner._SCAN_BLOCKED.values()))[0]
    owner._SCAN_FAILURES[domain.domain_id] = owner._SCAN_FAILURES.get(domain.domain_id, 0) + 1
    delay = min(5.0, max(.05, float(result.get("retry_after_seconds") or .2)))
    owner._SCAN_NEXT[domain.domain_id] = owner.time.monotonic() + delay
    owner._update_admission()
    return True


def retry_cleanup(owner, *, domain, identity):
    """Maintenance/same-intent entry: retry only one persisted original action."""
    with owner._CONDITION:
        if (owner._STOP or owner._DEADLINE is not None or not owner._STARTED or owner._THREAD is None
                or not owner._THREAD.is_alive() or not owner._check_carrier_health()
                or owner._owner_blocks_claiming()
                or (owner._ADMISSION is not None and "draining" in owner._ADMISSION.reasons())):
            raise OperationSettlementFenced("cleanup_retry_runtime_unavailable")
        owner._remember_domain(domain)
        owner._SCAN_INFLIGHT += 1
    try:
        from core.storage.operations import settlements
        with owner._operation_deadline() as deadline:
            result = settlements.retry_cleanup(domain=domain, identity=identity, deadline=deadline)
        with owner._operation_deadline() as deadline:
            diagnostics = settlements.cleanup_diagnostics(domain=domain, deadline=deadline)
        with owner._CONDITION:
            if owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("requires_domain_scan"):
                # Retrying an exact job cannot prove the rest of the domain.
                # Wake the carrier if scanner access is available.
                owner._SCAN_NEXT[domain.domain_id] = 0.0
                return result
            remaining = owner._cleanup_failure_result({"diagnostics": diagnostics})
            owner._SCAN_BLOCKED.pop(domain.domain_id, None)
            owner._SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
            if not owner._record_cleanup_result(domain, remaining):
                owner._SCAN_ERROR = sorted(set(owner._SCAN_BLOCKED.values()))[0] if owner._SCAN_BLOCKED else ""
                owner._SCAN_FAILURES[domain.domain_id] = 0
                owner._SCAN_NEXT[domain.domain_id] = 0.0
        return result
    finally:
        with owner._CONDITION:
            owner._SCAN_INFLIGHT -= 1
            owner._update_admission()
            owner._CONDITION.notify_all()


def _scan_pass(owner, settlements, domain, deadline):
    """单域最多连续推进八项或一百毫秒，所有动作使用同一截止时间。"""
    soft_deadline = min(deadline, owner.time.monotonic() + .1)
    result = None
    for _ in range(8):
        with owner._LOCK:
            if (owner._STOP or owner._owner_blocks_claiming() or owner.time.monotonic() >= deadline
                    or owner._attempt_deadline() < deadline):
                break
        result = settlements.run_cleanup_once(domain=domain, deadline=deadline)
        if (not isinstance(result, Mapping) or result.get("state") not in {"done", "superseded"}
                or owner._cleanup_failure_result(result) is not None
                or owner.time.monotonic() >= soft_deadline):
            break
    return result


def _scan_domains(owner):
    with owner._CONDITION:
        if owner._STOP or owner._owner_blocks_claiming():
            return
        domains = list(owner._DOMAINS.values())
    for domain in domains:
        with owner._CONDITION:
            if owner._STOP or owner._owner_blocks_claiming():
                return
            if owner._SCAN_NEXT.get(domain.domain_id, 0.0) > owner.time.monotonic():
                continue
            if (owner._SCAN_BLOCKED.get(domain.domain_id) in owner._PERMANENT_CODES
                    and (not owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("durable")
                         or owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("scan_failed_permanently"))):
                continue
            check_unfinished = owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {}).get("requires_domain_scan")
            owner._SCAN_INFLIGHT += 1
        try:
            from core.storage.operations import settlements
            with owner._operation_deadline() as deadline:
                result = _scan_pass(owner, settlements, domain, deadline)
                if check_unfinished and settlements.has_unfinished_blocking_cleanup(
                    domain=domain, deadline=deadline,
                ):
                    # 有限扫描可能跳过尚未到期的认领或等待重试的清理任务。
                    raise OperationSettlementPending("settlement_cleanup_scan_still_unverified")
            with owner._LOCK:
                if not owner._record_cleanup_result(domain, result):
                    owner._SCAN_BLOCKED.pop(domain.domain_id, None)
                    owner._SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
                    owner._SCAN_ERROR = (
                        sorted(set(owner._SCAN_BLOCKED.values()))[0] if owner._SCAN_BLOCKED else ""
                    )
                    owner._SCAN_FAILURES[domain.domain_id] = 0
                    owner._SCAN_NEXT[domain.domain_id] = owner.time.monotonic() + 0.2
                    owner._update_admission()
        except Exception as exc:
            with owner._LOCK:
                code, permanent = owner.classify_failure(exc)
                known = owner._SCAN_DIAGNOSTICS.get(domain.domain_id, {})
                read_only = isinstance(exc, CleanupDiagnosticReadUnavailable)
                if read_only and exc.diagnostics:
                    observed = owner._cleanup_failure_result({"diagnostics": exc.diagnostics})
                    if ((domain.domain_id not in owner._SCAN_BLOCKED or known.get("read_only_transient"))
                            and observed and observed.get("blocks_permit", True)):
                        owner._record_cleanup_result(domain, observed)
                        known = owner._SCAN_DIAGNOSTICS[domain.domain_id]
                    owner._SCAN_BLOCKED.setdefault(domain.domain_id, code)
                    known.pop("read_only_transient", None)
                    known.update(requires_domain_scan=True, blocks_permit=True)
                    owner._SCAN_DIAGNOSTICS[domain.domain_id] = known
                elif read_only and domain.domain_id in owner._SCAN_BLOCKED:
                    # A new read failure cannot erase a previous uncertain
                    # mutation or a known permanent/durable obligation.
                    if not known.get("blocks_permit", True):
                        # 原非阻塞动作不能证明读取失败后的全域；保留原身份和错误，等待完整复核。
                        known.update(requires_domain_scan=True, blocks_permit=True)
                elif not known.get("durable") or domain.domain_id not in owner._SCAN_BLOCKED:
                    owner._SCAN_BLOCKED[domain.domain_id] = code
                    if read_only:
                        owner._SCAN_DIAGNOSTICS[domain.domain_id] = {"read_only_transient": True}
                    elif not permanent or known.get("requires_domain_scan"):
                        owner._SCAN_DIAGNOSTICS[domain.domain_id] = {"requires_domain_scan": True}
                    else:
                        owner._SCAN_DIAGNOSTICS.pop(domain.domain_id, None)
                elif permanent:
                    owner._SCAN_BLOCKED[domain.domain_id] = code
                    known.update(scan_failed_permanently=True, requires_domain_scan=True, blocks_permit=True)
                else:
                    known["requires_domain_scan"] = True
                    known["blocks_permit"] = True
                # A transport failure cannot erase a known foreign durable
                # blocker. Owned scoped success proves only its own work.
                owner._SCAN_ERROR = sorted(set(owner._SCAN_BLOCKED.values()))[0]
                owner._update_admission()
                failures = owner._SCAN_FAILURES.get(domain.domain_id, 0) + 1
                owner._SCAN_FAILURES[domain.domain_id] = failures
                owner._SCAN_NEXT[domain.domain_id] = owner.time.monotonic() + min(
                    5.0, 0.1 * 2 ** min(failures, 6),
                )
        finally:
            with owner._CONDITION:
                owner._SCAN_INFLIGHT -= 1
                owner._CONDITION.notify_all()
