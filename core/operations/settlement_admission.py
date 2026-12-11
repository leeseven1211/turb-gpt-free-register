"""结算尾部范围取证、资源变动和认领前围栏。

运行时从 settlement 读取既有状态、锁和协调入口。该模块负责准入逻辑。
"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager


@contextmanager
def reserve_admission():
    """在持久认领前预留本地结算责任容量。"""
    from . import settlement

    with settlement._CONDITION:
        active = len(settlement._EXPECTED)
        owner_blocked = settlement._owner_blocks_claiming()
        granted = (
            not owner_blocked and settlement._check_integrity() and settlement._check_carrier_health()
            and not (settlement._THREAD is not None and settlement._STOP)
            and not settlement._overdue_operation()
            and active + settlement._RESERVATIONS < settlement._MAX_RESPONSIBILITIES
        )
        if granted:
            settlement._RESERVATIONS += 1
        elif settlement._ADMISSION is not None and not owner_blocked:
            settlement._ADMISSION.block("settlement")
    reservation = [False]
    token = settlement._RESERVATION.set(reservation if granted else None)
    try:
        yield granted
    finally:
        settlement._RESERVATION.reset(token)
        if granted:
            with settlement._CONDITION:
                if not reservation[0]:
                    settlement._RESERVATIONS -= 1
                settlement._update_admission()
                settlement._CONDITION.notify_all()


def _pending_tails():
    from . import settlement

    return [item for item in settlement._REGISTRY.values()
            if not item.released and (item.error_code or item._scope_error or item.intent is not None)]


@contextmanager
def resource_change(run_id, *, domain):
    """资源写入及提交期间撤销旧的账号隔离证据。"""
    from . import settlement

    with settlement._CONDITION:
        affected = [
            item for item in settlement._REGISTRY.values()
            if not item.released and item.ticket.get("domain_id") == domain.domain_id
            and item.ticket.get("run_id") == run_id
        ]
        for item in affected:
            item._resource_mutations += 1
            item._resource_generation += 1
            item._account_scope = None
        settlement._update_admission()
    try:
        yield
    finally:
        with settlement._CONDITION:
            for item in affected:
                item._resource_mutations -= 1
                item._resource_generation += 1
                item._account_scope = None
            settlement._update_admission()
            settlement._CONDITION.notify_all()


def _cleanup_account_local(execution, cleanup):
    from . import settlement

    if settlement._cleanup_confirmed(cleanup):
        return True
    from .concurrency import _PermitRenewal
    handle = cleanup.handle
    return (type(handle) is _PermitRenewal and handle.participating
            and handle is getattr(execution, "_permit_renewal", None)
            and cleanup.key == f"permit_heartbeat:{execution.permit_id}"
            and handle.identity == (
                str(execution._domain_url), str(execution.domain_schema),
                str(execution.permit_id), str(execution.execution_id)))


def _local_account_scope(item, intent):
    from . import settlement

    run = getattr(item.execution, "claimed_run", None)
    if (not isinstance(run, Mapping) or getattr(item.execution, "settlement_domain", None) is None
            or not run.get("id") or item.ticket.get("execution_key") != f"operation_run:{run['id']}"
            or item._disposition is not None or item._reconcile_required or item._blocked_error
            or item.error_code or item._scope_error or item._resource_mutations or intent is None
            or any(not settlement._cleanup_account_local(item.execution, cleanup) for cleanup in item._cleanups)
            or any(obligation.get("action_kind") not in {"run_log", "dependency_ready"}
                   for obligation in intent.obligations)):
        return None
    account, family = run.get("account_id"), run.get("resource_family")
    if type(account) is not int or account <= 0 or not isinstance(family, str) or not family:
        return None
    for lease, _ in item._leases:
        if not settlement._lease_confirmed(lease) and (
                getattr(lease, "run_id", None) != run["id"] or getattr(lease, "account_id", None) != account
                or getattr(lease, "resource_family", None) != family):
            return None
    return account, family


def _scope_is_proven(item):
    from . import settlement

    return (item._account_scope is not None
            and item._account_scope == settlement._local_account_scope(item, item.intent))


def _scope_in_storage(item, scope, *, conn=None):
    from core.storage.operations import settlements
    from . import settlement

    with settlement._operation_deadline() as deadline:
        try:
            isolated = settlements.account_tail_isolated(
                item.ticket, domain=item.execution.settlement_domain, account_id=scope[0],
                resource_family=scope[1], deadline=deadline, conn=conn)
            if settlement.time.monotonic() >= deadline:
                raise TimeoutError("账号隔离取证超时")
            return isolated
        except Exception as exc:
            with settlement._LOCK:
                # 先保留故障事实，再注销本次截止时间，避免其他采样短暂重新放行。
                item._scope_error = settlement.classify_failure(exc)[0]
                settlement._update_admission()
            raise


def _update_admission():
    from . import settlement

    if settlement._ADMISSION is None:
        return
    tails = settlement._pending_tails()
    full = len(settlement._EXPECTED) + settlement._RESERVATIONS >= settlement._MAX_RESPONSIBILITIES
    blocked = (not settlement._check_carrier_health() or (settlement._THREAD is not None and settlement._STOP)
               or settlement._overdue_operation() or full or bool(settlement._SCAN_BLOCKED)
               or any(not settlement._scope_is_proven(item) for item in tails))
    # 先关闭旧入口，再解除全局阻塞，避免切换中旧调用绕过范围检查。
    if tails:
        settlement._ADMISSION.block("settlement_scope")
    if blocked:
        settlement._ADMISSION.block("settlement")
    else:
        settlement._ADMISSION.unblock("settlement")
    if not tails:
        settlement._ADMISSION.unblock("settlement_scope")


def _candidate_scope(execution_key, scopes, claimed):
    kind, _, identifier = execution_key.partition(":")
    if kind not in {"operation_run", "registration_job"} or not identifier.isdecimal():
        return None
    accounts = [scope for scope in scopes if scope["kind"] == "account"]
    if len(accounts) != 1 or accounts[0].get("limit") != 1 or accounts[0].get("units", 1) != 1:
        return None
    account, _, family = str(accounts[0]["key"]).partition(":")
    if not account.isascii() or not account.isdecimal() or not family or int(account) <= 0:
        return None
    if claimed is not None:
        actual_family = "openai_interactive" if kind == "registration_job" else claimed.get("resource_family")
        if (str(claimed.get("id")) != identifier or str(claimed.get("account_id")) != account
                or actual_family != family):
            return None
    return int(account), family


def _candidate_fits(tails, execution_key, scopes, claimed=None):
    from . import settlement

    if not tails:
        return True
    candidate = settlement._candidate_scope(execution_key, scopes, claimed)
    return candidate is not None and all(
        settlement._scope_is_proven(item) and item._account_scope[0] != candidate[0]
        and item._account_scope[1] == candidate[1] for item in tails)


def claim_scope_may_match(execution_key, scopes, *, claimed=None):
    """调度预筛只读内存；真实认领仍需在事务内核对范围。"""
    from . import settlement

    with settlement._LOCK:
        return settlement._candidate_fits(settlement._pending_tails(), execution_key, scopes, claimed)


def _claim_healthy():
    from . import settlement

    reserved = settlement._RESERVATION.get()
    used = len(settlement._EXPECTED) + settlement._RESERVATIONS - int(reserved is not None and not reserved[0])
    return (
        not settlement._owner_blocks_claiming()
        and settlement._check_integrity() and settlement._check_carrier_health()
        and not (settlement._THREAD is not None and settlement._STOP) and not settlement._SCAN_BLOCKED
        and used < settlement._MAX_RESPONSIBILITIES and not settlement._overdue_operation()
    )


def claim_allowed(execution_key, scopes, *, conn, claimed=None):
    """在认领事务内复核责任和物理资源；查询期间允许原任务继续收尾。"""
    from . import settlement

    with settlement._LOCK:
        if not settlement._claim_healthy():
            settlement._update_admission()
            return False
        tails = settlement._pending_tails()
        if not settlement._candidate_fits(tails, execution_key, scopes, claimed):
            return False
        checks = [(item, item._account_scope) for item in tails]
    for item, scope in checks:
        isolated = settlement._scope_in_storage(item, scope, conn=conn)
        if not isolated:
            with settlement._LOCK:
                item._account_scope = None
                settlement._update_admission()
            return False
    with settlement._LOCK:
        current = settlement._pending_tails()
        return (settlement._claim_healthy() and all(item in tails for item in current)
                and settlement._candidate_fits(current, execution_key, scopes, claimed))
