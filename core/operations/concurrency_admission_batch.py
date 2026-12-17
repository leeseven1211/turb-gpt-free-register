"""同批受管执行的有限集合准入；提交后完整登记责任才交给派发器。"""
import uuid
import time
from types import MappingProxyType

from core.operations import concurrency_policy, permit_lifecycle, settlement
from core.operations.execution_context import AdmissionResult, ExecutionContext
from core.operations.concurrency_policy import ConcurrencyPolicyError, ConcurrencyStoreUnavailable
from core.runtime.execution_access import scoped_claim_allowed
from core.storage.operations import admission_work, permits
from core.operations.managed_admission_contracts import COMPAT_LIMIT, GROUP_LIMIT


def _block_registration(error, raw_results, contexts, requests, scopes, *, committed):
    from core.operations import managed_admission_recovery as recovery

    token = recovery.retain_pending(raw_results, contexts, requests, scopes, committed=committed,
                                    domain=getattr(error, "settlement_domain", None))
    if not isinstance(error, Exception):
        error.execution_contexts = tuple(contexts)
        error.admission_results = tuple(raw_results)
        error.pending_admission = token
        return
    failure = ConcurrencyStoreUnavailable("集合准入提交后责任登记失败，保留全部原许可")
    failure.execution_contexts = tuple(contexts)
    failure.admission_results = tuple(raw_results)
    failure.pending_admission = token
    raise failure from error


def _make_context(result, request, scopes):
    domain, ticket = result["settlement_domain"], result["settlement_ticket"]
    context = ExecutionContext(
        result["permit_id"], result["execution_id"], request["execution_key"], request["task_type"],
        result["claimed_run"], int(result["policy_revision"]), domain_schema=domain.permit_schema,
        _domain_url=domain.database_url, admission_scopes=tuple(MappingProxyType(scope) for scope in scopes),
    )
    context.settlement_ticket, context.settlement_domain = ticket, domain
    return context


def admit_managed_many(arguments, *, worker_pid):
    """输入只含连续同批同类型候选；返回值保留原始索引和未尝试事实。"""
    if not 1 <= len(arguments) <= GROUP_LIMIT:
        raise ValueError("集合准入候选数量必须在1到64之间")
    requests = []
    for item in arguments:
        classification = concurrency_policy.resolve_admission_class(item["task_type"])
        requests.append({"execution_key": str(item["execution_key"]), "task_type": classification.key,
                         "execution_id": uuid.uuid4().hex, "run_id": int(item["run_id"]),
                         "batch_key": str(item.get("batch_key") or ""), "metadata": {}, "worker_pid": worker_pid})
    if len({(item["task_type"], item["batch_key"]) for item in requests}) != 1:
        raise ValueError("集合准入只接受同批同类型执行")
    results, contexts, scopes_by_index = (), [], {}
    with permit_lifecycle.admission_in_progress():
        if permit_lifecycle.admission_registration_failed():
            return [{"admission": AdmissionResult(blocked_by=("settlement_registration",))} for _ in requests]
        from core.operations import managed_admission_recovery as recovery
        if recovery.status_pending():
            return [{"admission": AdmissionResult(blocked_by=("managed_admission_pending",))} for _ in requests]
        if not scoped_claim_allowed():
            return [{"admission": AdmissionResult(blocked_by=("runtime_not_ready",))} for _ in requests]

        def prepare(work, indices):
            values, revision, migration = concurrency_policy._policy(work)
            limits = work.managed_batch_limits([requests[index]["run_id"] for index in indices])
            prepared = []
            for index in indices:
                request, argument = requests[index], arguments[index]
                managed = limits.get(request["run_id"])
                if managed is None:
                    raise ConcurrencyPolicyError("bulk_ownership_missing", "批量执行归属缺失，暂停新准入")
                spec = concurrency_policy.resolve_admission_class(request["task_type"])
                scopes = [{"kind": "global", "key": "deployment", "limit": values["GLOBAL_TASK_WORKERS"]},
                          {"kind": "type", "key": spec.key, "limit": values[spec.config_key]},
                          *[dict(scope) for scope in argument.get("extra_scopes", ())],
                          {"kind": "batch", "key": f"operation:{managed['batch_id']}",
                           "limit": int(managed["desired_workers"])}]
                if any(isinstance(scope["limit"], bool) or int(scope["limit"]) < 1 for scope in scopes):
                    raise ConcurrencyPolicyError("concurrency_policy_invalid", "并发上限必须是正整数")
                scopes_by_index[index] = scopes
                prepared.append((scopes, revision, ["concurrency_policy_migration_required"] if migration else []))
            return prepared

        def verify(work, index, scopes, *, claimed=None, deadline=None):
            return scoped_claim_allowed() and settlement.claim_allowed(
                requests[index]["execution_key"], scopes, conn=work, claimed=claimed, deadline=deadline,
            )

        def verify_group(work, candidates, *, phase, deadline):
            from core.operations import settlement_claim
            return scoped_claim_allowed() and settlement_claim.claim_group_allowed(
                settlement, candidates, phase=phase, conn=work, deadline=deadline,
            ) and scoped_claim_allowed()

        with settlement.reserve_admissions(len(requests)) as reserved:
            if not reserved:
                return [{"admission": AdmissionResult(blocked_by=("settlement_capacity",))} for _ in requests]
            try:
                results = tuple(admission_work.try_admit_managed_many(
                    requests, owner=permits.current_owner(), prepare_policies=prepare,
                    verify_scope=verify, verify_group=verify_group,
                    deadline=time.monotonic() + 5., soft_seconds=.5,
                ))
            except ConcurrencyPolicyError:
                raise
            except BaseException as error:
                uncertain = getattr(error, "admission_results", ())
                if uncertain:
                    _block_registration(error, uncertain, contexts, requests, scopes_by_index, committed=False)
                if not isinstance(error, Exception):
                    raise
                raise ConcurrencyStoreUnavailable("集合并发存储不可用，暂停新准入") from error
            try:
                if any(result.get("retry_small") for result in results):
                    if (len(requests) > COMPAT_LIMIT and len(results) == len(requests) and all(
                            set(result) == {"attempted", "blocked_by", "retry_small"}
                            and result["retry_small"] is True and result["attempted"] is False
                            and result["blocked_by"] == [] for result in results)):
                        return [{"admission": AdmissionResult(), "attempted": False, "retry_small": True}
                                for _ in requests]
                    raise ValueError("集合准入兼容重试混有许可或不完整回滚事实")
                if len(results) != len(requests):
                    raise ValueError("集合准入返回数量不匹配")
                converted = []
                for index, (result, request) in enumerate(zip(results, requests)):
                    context = _make_context(result, request, scopes_by_index[index]) if result.get("permit_id") else None
                    if context is not None:
                        contexts.append(context)
                    converted.append({"admission": AdmissionResult(context, tuple(result.get("blocked_by", ()))),
                                      "attempted": result.get("attempted", True), "fallback": result.get("fallback", False)})
                for context in contexts:
                    settlement.register_execution(context, context.settlement_ticket)
            except BaseException as error:
                _block_registration(error, results, contexts, requests, scopes_by_index, committed=True)
                raise
            return converted
