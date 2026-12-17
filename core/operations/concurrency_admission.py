"""批量观察等待原因，以及在原事务中认领任务和执行许可。"""
from __future__ import annotations

from core.storage.operations import policy as storage_policy

import uuid
from collections.abc import Callable, Mapping
from contextlib import nullcontext
from types import MappingProxyType
from typing import Any

from core.operations import concurrency_policy, permit_lifecycle
from core.operations.concurrency_policy import (
    ConcurrencyPolicyError,
    ConcurrencyStoreUnavailable,
    _scope_policy,
    resolve_admission_class,
)
from core.operations.execution_context import AdmissionResult, ExecutionContext
from core.storage.operations import permits, admission_work


def observe_waiting_many(requests: list[dict], *, prepare_scopes=None) -> list[AdmissionResult]:
    """同一观察事务仅读一次全局策略与活动许可。"""
    if not requests:
        return []
    normalized = [{**item, "task_type": resolve_admission_class(item["task_type"]).key} for item in requests]
    def policies(conn):
        conn = admission_work.admission_work(conn)
        values, revision, migration_required = concurrency_policy._policy(conn)
        prepared = prepare_scopes(conn) if prepare_scopes else {}
        result = []
        for item in normalized:
            classification = resolve_admission_class(item["task_type"])
            scopes = [{"kind": "global", "key": "deployment", "limit": values["GLOBAL_TASK_WORKERS"]},
                      {"kind": "type", "key": classification.key, "limit": values[classification.config_key]}]
            if item.get("batch_key") is not None and item.get("batch_limit") is not None:
                scopes.append({"kind": "batch", "key": str(item["batch_key"]), "limit": int(item["batch_limit"])})
            additional = prepared.get(item["execution_key"], item.get("extra_scopes"))
            additional = additional(conn) if callable(additional) else additional
            scopes.extend(dict(scope) for scope in (additional or []))
            if any(isinstance(scope["limit"], bool) or int(scope["limit"]) < 1 for scope in scopes):
                raise ConcurrencyPolicyError("concurrency_policy_invalid", "并发上限必须是正整数")
            result.append((scopes,revision,["concurrency_policy_migration_required"] if migration_required else []))
        return result
    try:
        results = admission_work.observe_waiting_many(normalized, policy=policies)
    except ConcurrencyPolicyError:
        raise
    except Exception as exc:
        raise ConcurrencyStoreUnavailable("等待原因存储不可用，任务继续排队") from exc
    return [AdmissionResult(blocked_by=tuple(item["blocked_by"])) for item in results]


def observe_waiting(*, execution_key: str, task_type: str,
                    batch_key: str | None = None,batch_limit: int | None = None,
                    run_id: int | None = None,metadata: Mapping | None = None,
                    extra_scopes: list[dict] | None = None) -> AdmissionResult:
    return observe_waiting_many([dict(execution_key=execution_key,task_type=task_type,batch_key=batch_key,
        batch_limit=batch_limit,run_id=run_id,
        metadata=dict(metadata or {}),extra_scopes=extra_scopes)])[0]


def try_admit_and_claim(*, execution_key: str, task_type: str,
                        claim: Callable[[Any, str], Mapping | None], execution_id: str | None = None,
                        batch_key: str | None = None, batch_limit: int | None = None,
                        run_id: int | None = None, metadata: Mapping | None = None,
                        extra_scopes: list[dict] | None = None) -> AdmissionResult:
    from core.operations import settlement
    from core.runtime.execution_access import scoped_claim_allowed
    from core.runtime.process import get_runtime_context

    with permit_lifecycle.admission_in_progress():
        if permit_lifecycle.admission_registration_failed():
            return AdmissionResult(blocked_by=("settlement_registration",))
        from core.operations import managed_admission_recovery as recovery
        if recovery.status_pending():
            return AdmissionResult(blocked_by=("managed_admission_pending",))
        if not scoped_claim_allowed():
            return AdmissionResult(blocked_by=("runtime_not_ready",))
        classification = resolve_admission_class(task_type)
        execution_id = str(execution_id or uuid.uuid4().hex)
        if not execution_key or not callable(claim):
            raise ConcurrencyPolicyError("concurrency_policy_invalid", "准入缺少稳定执行身份或原子认领函数")
        owner = permits.current_owner()
        read_policy = _scope_policy(classification, batch_key=batch_key, batch_limit=batch_limit,
                                    extra_scopes=extra_scopes)
        admission_scopes = []

        def policy(conn):
            nonlocal admission_scopes
            admission_scopes, revision, blocks = read_policy(conn)
            return admission_scopes, revision, blocks

        def guarded_claim(conn, claim_execution_id):
            if not scoped_claim_allowed():
                return None
            # 容量与公平已通过后才复核尾项，满额候选不重复执行结算查询。
            if not settlement.claim_allowed(execution_key, admission_scopes, conn=conn):
                raise permits.ClaimUnavailable("account_busy")
            claimed = claim(conn, claim_execution_id)
            if claimed is None or not scoped_claim_allowed():
                return None
            # 领取结果可能确定新的账号或任务，保存点内再次核对才能回滚本次领取。
            if not settlement.claim_allowed(execution_key, admission_scopes, conn=conn, claimed=claimed):
                raise permits.ClaimUnavailable("account_busy")
            return claimed

        participates = storage_policy.participates_settlement(str(execution_key), classification.key, metadata or {})
        reservation = settlement.reserve_admission() if participates else nullcontext(True)
        with reservation as reserved:
            if not reserved:
                return AdmissionResult(blocked_by=("settlement_capacity",))
            if not scoped_claim_allowed():
                return AdmissionResult(blocked_by=("runtime_not_ready",))
            try:
                result = admission_work.try_admit(execution_key=str(execution_key), task_type=classification.key,
                                           execution_id=execution_id, run_id=run_id, batch_key=str(batch_key or ""),
                                           owner=owner, metadata=dict(metadata or {}), policy=policy, claim=guarded_claim)
            except ConcurrencyPolicyError:
                raise
            except Exception as exc:
                raise ConcurrencyStoreUnavailable("并发存储不可用，暂停新准入") from exc
            if not result.get("permit_id"):
                return AdmissionResult(blocked_by=tuple(result.get("blocked_by") or ()))
            runtime = get_runtime_context()
            if not result.get("settlement_ticket") and runtime is not None and runtime.mode == "worker":
                # 交给执行方前登记许可，避免排空时漏计这段交接。
                permit_lifecycle.track_legacy_admission(result["permit_id"], execution_id)
            context = ExecutionContext(result["permit_id"], execution_id, str(execution_key), classification.key,
                                       result["claimed_run"], int(result["policy_revision"]),
                                       admission_scopes=tuple(MappingProxyType(scope) for scope in admission_scopes))
            if result.get("settlement_ticket"):
                context.settlement_ticket = result["settlement_ticket"]
                context.settlement_domain = result["settlement_domain"]
                context.domain_schema = context.settlement_domain.permit_schema
                from core.storage.database_identity import capture_database
                context._domain_url = capture_database(context.settlement_domain.database_url)
                try:
                    settlement.register_execution(context, context.settlement_ticket)
                except Exception as exc:
                    # 认领和凭据已提交，保留执行身份与许可，由恢复流程接手。
                    error = ConcurrencyStoreUnavailable("执行收尾责任登记失败，保留原许可")
                    error.execution_context = context
                    permit_lifecycle.mark_admission_registration_failed()
                    if runtime is not None:
                        runtime.admission.block("settlement_registration")
                    raise error from exc
            return AdmissionResult(context)
