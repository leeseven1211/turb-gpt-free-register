"""普通同批新 Run 的有界原子准入；提交后才交付结果。"""
import time
from psycopg.rows import dict_row
from core.operations.managed_admission_contracts import COMPAT_LIMIT, GROUP_LIMIT
from core.storage.operations import common, permits
from core.storage.operations.managed_admission_locks import _prepare
from core.storage.operations.managed_admission_grants import _grant, _permit
from core.storage.operations.managed_admission_batch import _eligible, _try_group
from core.storage.operations import managed_admission_state as state
from core.storage.operations.permit_admission import _capacity_reasons
from core.storage.operations.settlement_identity import _verify_domain_identity


class _BatchProofRejected(Exception):
    """提交前的组范围证明拒绝，整事务回滚后只返回普通阻塞结果。"""


class _WideGroupUnavailable(Exception):
    """宽组不适用，必须确认外事务回滚后才允许按兼容小组重试。"""


def _validate(requests):
    rows = [dict(row) for row in requests]
    if not 1 <= len(rows) <= GROUP_LIMIT:
        raise ValueError(f"受管批量准入仅接受一至{GROUP_LIMIT}个候选")
    for key in ("execution_key", "run_id", "execution_id"):
        if len({str(row[key]) for row in rows}) != len(rows):
            raise ValueError("同组准入的执行身份不能重复")
    if len({row["task_type"] for row in rows}) != 1 or len({row.get("batch_key") for row in rows}) != 1:
        raise ValueError("受管批量准入必须属于同一类型和批次")
    for row in rows:
        if row["execution_key"] != f"operation_run:{int(row['run_id'])}":
            raise ValueError("受管执行身份不匹配")
    return rows


def _policy_matches(locked, scopes, limit):
    run = locked.run
    account, family = run.get("account_id"), str(run.get("resource_family") or "openai_interactive")
    expected = {f"{int(account)}:{family}"} if account else set()
    data = run.get("data") or {}
    if account and family == "registration_completion" and data.get("registration_completion"):
        expected.add(f"{int(account)}:openai_interactive")
    accounts = [scope for scope in scopes if scope["kind"] == "account"]
    batches = [scope for scope in scopes if scope["kind"] == "batch"]
    return (len(accounts) == len(expected) and {scope["key"] for scope in accounts} == expected
        and all(scope["limit"] == 1 and scope.get("units", 1) == 1 for scope in accounts)
        and len(batches) == 1 and batches[0]["key"] == f"operation:{limit['batch_id']}"
        and int(batches[0]["limit"]) == int(limit["desired_workers"]) and batches[0].get("units", 1) == 1)


def _run(conn, requests, results, *, domain, owner, prepare_policies, verify_scope,
         verify_group, deadline, soft_seconds):
    from core.storage.operations.admission_work import AdmissionWork
    prepared, limits = _prepare(conn, requests, results)
    wide = len(requests) > COMPAT_LIMIT
    if wide and any(row.get("fallback") for row in results):
        raise _WideGroupUnavailable()
    if not prepared:
        if any(row["blocked_by"] for row in results):
            state._requests(conn, requests, {}, results, schema=domain.permit_schema)
        return
    indices = tuple(prepared)
    work = AdmissionWork(conn, managed_limits=limits)
    try:
        values = prepare_policies(work, indices)
        if len(values) != len(indices):
            raise ValueError("批量策略未覆盖已锁候选")
        policies = dict(zip(indices, values))
        for index, (scopes, revision, blocks) in tuple(policies.items()):
            limit = limits[int(requests[index]["run_id"])]
            if (requests[index].get("batch_key") != f"operation:{limit['batch_id']}"
                    or not _policy_matches(prepared[index], scopes, limit)):
                policies[index] = scopes, revision, [*blocks, "not_claimable"]
        if (any(item.isolation != "read committed" for item in prepared.values())
                or any(len([scope for scope in scopes if scope["kind"] == "account"]) != 1
                       for scopes, _revision, _blocks in policies.values())):
            verify_group = None
        if wide and (verify_group is None or not _eligible(prepared, policies, wide=True)):
            raise _WideGroupUnavailable()
        counts, active = state._usage(conn, domain.permit_schema)
        cursor, ready = state._requests(conn, requests, policies, results, schema=domain.permit_schema)
        for index, result in enumerate(results):
            if result["blocked_by"] or result.get("fallback"):
                ready.pop(requests[index]["execution_key"], None)
        grouped = _try_group(conn, requests, prepared, policies, counts, active, cursor, ready,
            work=work, domain=domain, owner=owner, verify_group=verify_group, deadline=deadline,
            soft_seconds=soft_seconds, rejected=_BatchProofRejected)
        if grouped is not None:
            admitted, blocked, granted = grouped
            for index, result in admitted.items():
                results[index] = result
            for index, reasons in blocked.items():
                results[index] = {"attempted": True, "blocked_by": reasons}
            if not verify_group(work, tuple(granted), phase="final", deadline=deadline):
                raise _BatchProofRejected()
            return
        if wide:
            # 严禁在已锁宽组的同一事务内进入逐项兼容分支。
            raise _WideGroupUnavailable()
        started = time.monotonic()
        group_prepared, granted = False, []
        for position, index in enumerate(indices):
            if time.monotonic() >= deadline:
                raise TimeoutError("批量准入总期限已到")
            if position and time.monotonic() - started >= soft_seconds:
                break
            request = requests[index]
            key = request["execution_key"]
            scopes, revision, policy_blocks = policies[index]
            reasons = list(policy_blocks) + _capacity_reasons(scopes, counts)
            if key in active:
                reasons.append("execution_active")
            if not reasons and not state._turn(request, ready, counts, active, cursor):
                reasons.append("fairness_turn")
            if reasons:
                reasons = list(dict.fromkeys(reasons))
                state._blocked(conn, key, reasons, ready, domain.permit_schema)
                results[index] = {"attempted": True, "blocked_by": reasons}
                continue
            try:
                with conn.transaction():
                    candidate = dict(index=index, execution_key=key, scopes=scopes, claimed=None)
                    if verify_group is not None and not group_prepared:
                        candidates = tuple(dict(index=i, execution_key=requests[i]["execution_key"],
                            scopes=policies[i][0], claimed=None) for i in indices)
                        if not verify_group(work, candidates, phase="pre", deadline=deadline):
                            raise _BatchProofRejected()
                        group_prepared = True
                        started = time.monotonic()
                    allowed = (verify_group(work, (candidate,), phase="memory", deadline=deadline)
                               if verify_group is not None
                               else verify_scope(work, index, scopes, claimed=None, deadline=deadline))
                    if not allowed:
                        raise permits.ClaimUnavailable("account_busy")
                    claimed = _grant(conn, request, prepared[index], scopes, revision, domain=domain, owner=owner)
                    candidate = {**candidate, "claimed": claimed}
                    allowed = (verify_group(work, (candidate,), phase="memory", deadline=deadline)
                               if verify_group is not None
                               else verify_scope(work, index, scopes, claimed=claimed, deadline=deadline))
                    if not allowed:
                        raise permits.ClaimUnavailable("account_busy")
                    result = _permit(conn, request, claimed, scopes, revision, domain=domain, owner=owner)
            except permits.ClaimUnavailable as exc:
                state._blocked(conn, key, [exc.code], ready, domain.permit_schema)
                results[index] = {"attempted": True, "blocked_by": [exc.code]}
                continue
            except permits._ClaimRejected:
                state._blocked(conn, key, ["not_claimable"], ready, domain.permit_schema)
                results[index] = {"attempted": True, "blocked_by": ["not_claimable"]}
                continue
            results[index] = result
            granted.append(candidate)
            state._granted(conn, request, scopes, counts, active, cursor, ready, domain.permit_schema)
        if verify_group is not None and granted:
            if not verify_group(work, tuple(granted), phase="final", deadline=deadline):
                raise _BatchProofRejected()
    finally:
        work._invalidate()


def _try_many(requests, *, prepare_policies, verify_scope, deadline, owner, domain=None,
              soft_seconds=0.1, verify_group=None):
    from core.storage.database_identity import capture_database
    requests = _validate(requests)
    database = capture_database(permits.postgres.database_url())
    domain = domain or permits._settlement_domain()
    _verify_domain_identity(domain)
    record_schema = permits.postgres.schema_name()
    results = [{"attempted": False, "blocked_by": []} for _ in requests]
    if (not domain.operation_schema == domain.permit_schema == record_schema
            or capture_database(domain.database_url) != database):
        return [{**row, "fallback": True} for row in results]
    if time.monotonic() >= deadline:
        raise TimeoutError("批量准入总期限已到")
    commit_started = False
    try:
        with common.settlement_scope(domain, deadline=deadline):
            permits.ensure_tables()
            if time.monotonic() >= deadline:
                raise TimeoutError("批量准入总期限已到")
            with permits.postgres.connect(domain.database_url, row_factory=dict_row, deadline=deadline) as conn:
                permits.admission_lock(conn, schema=domain.permit_schema)
                _run(conn, requests, results, domain=domain, owner=owner, prepare_policies=prepare_policies,
                     verify_scope=verify_scope, verify_group=verify_group, deadline=deadline,
                     soft_seconds=max(0, float(soft_seconds)))
                with conn.cursor() as cur:
                    permits.postgres._apply_deadline(cur, deadline)
                commit_started = True
                conn.commit()
    except _WideGroupUnavailable as exc:
        if commit_started:
            exc.commit_uncertain = True
            exc.admission_results = tuple(results)
            exc.settlement_domain = domain
            raise
        # 此处所有 connection/scope 已退出且回滚成功；未知提交不经过此标记。
        return [{"attempted": False, "blocked_by": [], "retry_small": True} for _ in requests]
    except _BatchProofRejected:
        return [{"attempted": True, "blocked_by": ["account_busy"]} for _ in requests]
    except BaseException as exc:
        if commit_started:
            exc.commit_uncertain = True
            exc.admission_results = tuple(results)
            exc.settlement_domain = domain
        raise
    return results
