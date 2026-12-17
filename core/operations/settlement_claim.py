"""在认领事务内集合复核结算范围，并接续验证期间新进入的账号。"""
from collections import defaultdict

from core.storage.operations import admission_work
from .managed_admission_contracts import GROUP_LIMIT
from .settlement_route_scope import RouteScope


def _batch_in_storage(owner, checks, *, conn, deadline):
    groups = defaultdict(list)
    for item, (scope, generation) in checks.items():
        groups[item.execution.settlement_domain].append((item, scope))
    results = {}
    for domain, members in groups.items():
        # 单项沿用兼容边界，批量路径只做一次集合查询。
        if len(members) == 1:
            item, scope = members[0]
            results[item] = owner._scope_in_storage(item, scope, conn=conn, deadline=deadline)
            continue
        payloads = []
        for item, scope in members:
            evidence = {"route_proof": scope.proof} if isinstance(scope, RouteScope) else {}
            payloads.append({"ticket": item.ticket, "account_id": scope[0], "resource_family": scope[1], **evidence})
        with owner._operation_deadline(deadline) as deadline:
            try:
                values = admission_work.account_tails_isolated(
                    payloads, domain=domain, deadline=deadline, conn=conn,
                )
                if owner.time.monotonic() >= deadline:
                    raise TimeoutError("账号集合隔离取证超时")
                if len(values) != len(members):
                    raise ValueError("账号集合隔离取证结果数量不匹配")
            except Exception as exc:
                with owner._LOCK:
                    for item, _ in members:
                        item._scope_error = owner.classify_failure(exc)[0]
                    owner._update_admission()
                raise
        results.update((item, valid) for (item, _), valid in zip(members, values))
    return results


def claim_allowed(owner, execution_key, scopes, *, conn, claimed=None, deadline=None):
    """保留换代和冲突围栏，仅对本次尚未证明的收尾账号执行数据库核验。"""
    with owner._operation_deadline(deadline) as deadline:
        return _claim_with_deadline(owner, execution_key, scopes, conn=conn, claimed=claimed, deadline=deadline)


def _claim_with_deadline(owner, execution_key, scopes, *, conn, claimed, deadline):
    candidate = {"execution_key": execution_key, "scopes": scopes, "claimed": claimed}
    return _prove_group(owner, (candidate,), conn=conn, deadline=deadline, phase="single")


def claim_group_allowed(owner, candidates, *, phase, conn, deadline=None):
    """组前与组末各自重新取证；中间内存检查不能授予提交权限。"""
    candidates = tuple(candidates)
    if phase not in {"pre", "memory", "final"} or not 1 <= len(candidates) <= GROUP_LIMIT:
        raise ValueError(f"结算组校验必须指定有效阶段和一至{GROUP_LIMIT}个候选")
    with owner._operation_deadline(deadline) as deadline:
        return _prove_group(owner, candidates, conn=conn, deadline=deadline, phase=phase)


def _fits(owner, current, candidates, phase):
    if phase == "pre":
        return all(owner._scope_is_proven(item) for item in current)
    for candidate in candidates:
        key, scopes, claimed = candidate["execution_key"], candidate["scopes"], candidate["claimed"]
        if not owner._candidate_fits(current, key, scopes, claimed):
            return False
    return True


def _prove_group(owner, candidates, *, conn, deadline, phase):
    # 每次调用从空集合开始，final绝不继承pre或其他候选的数据库通过位。
    verified = {}
    while True:
        with owner._LOCK:
            if owner.time.monotonic() >= deadline:
                error = TimeoutError("账号增量核验总期限已到")
                for item in owner._pending_tails():
                    item._scope_error = owner.classify_failure(error)[0]
                owner._update_admission()
                raise error
            if not owner._claim_healthy():
                owner._update_admission()
                return False
            current = owner._pending_tails()
            if not _fits(owner, current, candidates, phase):
                return False
            if phase == "memory":
                return True
            checks = {
                item: (item._account_scope, item._resource_generation) for item in current
                if verified.get(item) != (item._account_scope, item._resource_generation)
            }
            if not checks:
                return True
        # 公共准入事务内不会有新许可发放，新增尾项只来自已经在跑的有限执行。
        # 每轮只补查新增或换代项，独立账号进入结算不会推翻整次认领。
        if len(checks) == 1:
            item, (scope, _) = next(iter(checks.items()))
            results = {item: owner._scope_in_storage(item, scope, conn=conn, deadline=deadline)}
        else:
            results = _batch_in_storage(owner, checks, conn=conn, deadline=deadline)
        with owner._LOCK:
            for item, (scope, generation) in checks.items():
                if item.released:
                    continue
                if not results[item]:
                    if item._resource_generation == generation and item._account_scope == scope:
                        item._account_scope = None
                        owner._update_admission()
                    return False
                if item._resource_generation == generation and item._account_scope == scope:
                    verified[item] = scope, generation
