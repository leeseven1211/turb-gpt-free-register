"""结算尾部范围取证、资源变动和认领前围栏。

准入逻辑使用调用方提供的结算状态、锁和协调入口。
"""
from __future__ import annotations

from core.storage.operations.admission_work import AdmissionWork

from collections.abc import Mapping
from contextlib import contextmanager

from . import operation_run_dispatcher
from .settlement_route_scope import RouteScope, owned_route_scope


@contextmanager
def reserve_admission(owner):
    """在持久认领前预留本地结算责任容量。"""
    with owner._CONDITION:
        active = len(owner._EXPECTED)
        owner_blocked = owner._owner_blocks_claiming()
        granted = (
            not owner_blocked and owner._check_integrity() and owner._check_carrier_health()
            and not (owner._THREAD is not None and owner._STOP)
            and not owner._overdue_operation()
            and active + owner._RESERVATIONS < owner._MAX_RESPONSIBILITIES
        )
        if granted:
            owner._RESERVATIONS += 1
        elif owner._ADMISSION is not None and not owner_blocked:
            owner._ADMISSION.block("settlement")
    reservation = [False]
    token = owner._RESERVATION.set(reservation if granted else None)
    try:
        yield granted
    finally:
        owner._RESERVATION.reset(token)
        if granted:
            with owner._CONDITION:
                if not reservation[0]:
                    owner._RESERVATIONS -= 1
                owner._update_admission()
                owner._CONDITION.notify_all()


def _pending_tails(owner):
    return [item for item in owner._REGISTRY.values()
            if not item.released and (item.error_code or item._scope_error or item.intent is not None)]


@contextmanager
def resource_change(owner, run_id, *, domain):
    """资源写入及提交期间撤销旧的账号隔离证据。"""
    with owner._CONDITION:
        affected = [
            item for item in owner._REGISTRY.values()
            if not item.released and item.ticket.get("domain_id") == domain.domain_id
            and item.ticket.get("run_id") == run_id
        ]
        for item in affected:
            item._resource_mutations += 1
            item._resource_generation += 1
            item._account_scope = None
        owner._update_admission()
    try:
        yield
    finally:
        with owner._CONDITION:
            for item in affected:
                item._resource_mutations -= 1
                item._resource_generation += 1
                item._account_scope = None
            owner._update_admission()
            owner._CONDITION.notify_all()


def _cleanup_account_local(owner, execution, cleanup):
    if owner._cleanup_confirmed(cleanup):
        return True
    from .concurrency import _PermitRenewal
    handle = cleanup.handle
    return (type(handle) is _PermitRenewal and handle.participating
            and handle is getattr(execution, "_permit_renewal", None)
            and cleanup.key == f"permit_heartbeat:{execution.permit_id}"
            and handle.identity == (
                str(execution._domain_url), str(execution.domain_schema),
                str(execution.permit_id), str(execution.execution_id)))


def _account_obligation(owner, item, obligation):
    kind = obligation.get("action_kind")
    if kind in {"run_log", "dependency_ready"}:
        return True
    # 外部线路和历史义务沿用原规则，等回调退出、句柄归还并核对持久清理结果。
    if (kind != "resource_release" or item._receipt is None or not item.callback_exited
            or item.callback_active or obligation.get("blocks_permit") is not True):
        return False
    payload = obligation.get("payload")
    if (not isinstance(payload, Mapping) or type(payload.get("run_id")) is not int
            or payload["run_id"] != item.ticket.get("run_id")
            or payload.get("execution_id") != item.ticket["execution_id"]
            or not isinstance(payload.get("resource_uuid"), str) or not payload["resource_uuid"]
            or type(payload.get("resource_id")) is not int or payload["resource_id"] <= 0
            or obligation.get("resource_identity") != f"operation-resource:{payload['resource_uuid']}"):
        return False
    return any(cleanup.blocking and cleanup.key == payload.get("external_id")
               and owner._cleanup_confirmed(cleanup)
               and vars(cleanup.handle).get("resource_id") == payload["resource_id"]
               and vars(cleanup.handle).get("resource_uuid") == payload["resource_uuid"]
               for cleanup in item._cleanups)


def _local_account_scope(owner, item, intent):
    run = getattr(item.execution, "claimed_run", None)
    if (not isinstance(run, Mapping) or getattr(item.execution, "settlement_domain", None) is None
            or not run.get("id") or item.ticket.get("execution_key") != f"operation_run:{run['id']}"
            or item._disposition is not None or item._reconcile_required or item._blocked_error
            or item.error_code or item._scope_error or item._resource_mutations or intent is None):
        return None
    account, family = run.get("account_id"), run.get("resource_family")
    if type(account) is not int or account <= 0 or not isinstance(family, str) or not family:
        return None
    for lease, _ in item._leases:
        if not owner._lease_confirmed(lease) and (
                getattr(lease, "run_id", None) != run["id"] or getattr(lease, "account_id", None) != account
                or getattr(lease, "resource_family", None) != family):
            return None
    if any(job.get("action_kind") == "resource_release" for job in intent.obligations):
        routes = owned_route_scope(owner, item, intent, account, family)
        if routes is not None:
            return routes
    if (any(not owner._cleanup_account_local(item.execution, cleanup) for cleanup in item._cleanups)
            or any(not _account_obligation(owner, item, obligation) for obligation in intent.obligations)):
        return None
    return account, family


def _scope_is_proven(owner, item):
    return (item._account_scope is not None
            and item._account_scope == owner._local_account_scope(item, item.intent))


def _scope_in_storage(owner, item, scope, *, conn=None):
    from core.storage.operations import admission_work
    with owner._operation_deadline() as deadline:
        try:
            # 首次移交尚未发布 item.intent，使用与本次资源代次一起截取的不可变证据。
            evidence = {"route_proof": scope.proof} if isinstance(scope, RouteScope) else {}
            isolated = admission_work.account_tail_isolated(
                item.ticket, domain=item.execution.settlement_domain, account_id=scope[0],
                resource_family=scope[1], deadline=deadline, conn=conn, **evidence)
            if owner.time.monotonic() >= deadline:
                raise TimeoutError("账号隔离取证超时")
            return isolated
        except Exception as exc:
            with owner._LOCK:
                # 先保留故障事实，再注销本次截止时间，避免其他采样短暂重新放行。
                item._scope_error = owner.classify_failure(exc)[0]
                owner._update_admission()
            raise


def refresh_resource_scope(owner, item):
    """仅在原回执交接后重新取证，数据库 I/O 期间不持有登记锁。"""
    with owner._LOCK:
        if item._account_scope is not None or item.released or owner._STOP:
            return
        scope = owner._local_account_scope(item, item.intent)
        generation = item._resource_generation
    if scope is None:
        return
    try:
        if not owner._scope_in_storage(item, scope):
            return
    except Exception:
        # 取证入口已发布错误。其他任务继续等待，原执行仍要完成清理和归还。
        return
    with owner._LOCK:
        if (not item.released and item._resource_generation == generation
                and scope == owner._local_account_scope(item, item.intent)):
            item._account_scope = scope
            owner._update_admission()


def _update_admission(owner, *, permit_released=False):
    if owner._ADMISSION is None:
        return
    tails = owner._pending_tails()
    full = len(owner._EXPECTED) + owner._RESERVATIONS >= owner._MAX_RESPONSIBILITIES
    blocked = (not owner._check_carrier_health() or (owner._THREAD is not None and owner._STOP)
               or owner._overdue_operation() or full or bool(owner._blocking_scans())
               or any(not owner._scope_is_proven(item) for item in tails))
    before = owner._ADMISSION.reasons() if not blocked else ()
    # 先关闭旧入口，再解除全局阻塞，避免切换中旧调用绕过范围检查。
    if tails:
        owner._ADMISSION.block("settlement_scope")
    if blocked:
        owner._ADMISSION.block("settlement")
    else:
        owner._ADMISSION.unblock("settlement")
    if not tails:
        owner._ADMISSION.unblock("settlement_scope")
    # 多个账号同时收尾时，归还一份许可也会腾出额度，门禁名称可能不变。
    if permit_released or "settlement" in before or (not tails and "settlement_scope" in before):
        if not set(owner._ADMISSION.reasons()) - {"settlement_scope"}:
            operation_run_dispatcher.notify_dispatch()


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


def _candidate_fits(owner, tails, execution_key, scopes, claimed=None):
    if not tails:
        return True
    candidate = owner._candidate_scope(execution_key, scopes, claimed)
    return candidate is not None and all(
        owner._scope_is_proven(item) and item._account_scope[0] != candidate[0]
        and item._account_scope[1] == candidate[1] for item in tails)


def claim_scope_may_match(owner, execution_key, scopes, *, claimed=None):
    """调度预筛只读内存；真实认领仍需在事务内核对范围。"""
    with owner._LOCK:
        return owner._candidate_fits(owner._pending_tails(), execution_key, scopes, claimed)


def _claim_healthy(owner):
    reserved = owner._RESERVATION.get()
    used = len(owner._EXPECTED) + owner._RESERVATIONS - int(reserved is not None and not reserved[0])
    return (
        not owner._owner_blocks_claiming()
        and owner._check_integrity() and owner._check_carrier_health()
        and not (owner._THREAD is not None and owner._STOP) and not owner._blocking_scans()
        and used < owner._MAX_RESPONSIBILITIES and not owner._overdue_operation()
    )


def claim_allowed(owner, execution_key, scopes, *, conn: AdmissionWork | None, claimed=None, verified=None):
    """在认领事务内复核责任和物理资源；查询期间允许原任务继续收尾。"""
    tail_ctx = getattr(owner, "_VERIFIED_TAILS", None)
    cache = verified if verified is not None else (tail_ctx.get() if tail_ctx is not None else None)
    checked = cache if cache is not None else {}
    for _ in range(3):
        with owner._LOCK:
            if not owner._claim_healthy():
                owner._update_admission()
                return False
            tails = owner._pending_tails()
            if not owner._candidate_fits(tails, execution_key, scopes, claimed):
                return False
            if cache is not None:
                active = {id(item) for item in tails}
                for stale in [key for key in checked if key not in active]:
                    checked.pop(stale, None)
            checks = [(item, item._account_scope, item._resource_generation) for item in tails
                      if checked.get(id(item)) != (item, item._account_scope, item._resource_generation)]
            if not checks:
                return True
        for item, scope, generation in checks:
            if not owner._scope_in_storage(item, scope, conn=conn):
                checked.pop(id(item), None)
                with owner._LOCK:
                    if item.released:
                        continue
                    if item._resource_generation == generation and item._account_scope == scope:
                        item._account_scope = None
                        owner._update_admission()
                return False
            checked[id(item)] = (item, scope, generation)
        with owner._LOCK:
            current = owner._pending_tails()
            if not owner._claim_healthy() or not owner._candidate_fits(current, execution_key, scopes, claimed):
                return False
            if all(checked.get(id(item)) == (item, item._account_scope, item._resource_generation) for item in current):
                return True
    return False
