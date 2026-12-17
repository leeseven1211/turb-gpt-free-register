"""Run 的许可认领、延期观察和未启动交接。"""
from __future__ import annotations

import os
from collections.abc import Callable, Mapping
from typing import Any

from core.operations.operation_config_snapshot import _thaw
from core.operations.operation_registry import _DISPATCH_CAPACITY_HANDLERS, _DISPATCH_HANDLER_LOCK
from core.operations.settlement_contracts import seal_intent
from core.operations.managed_admission_candidates import _wide_group
from core.operations.managed_admission_contracts import COMPAT_LIMIT, GROUP_LIMIT


def _operation_admission_arguments(run: Mapping[str, Any], capacity_handler=None, *, observation=False) -> dict:
    from core.operations import concurrency

    task_type = str(run.get("task_type") or "")
    classification = concurrency.resolve_admission_class(run)
    data = run.get("data") if isinstance(run.get("data"), Mapping) else {}
    batch_key = f"operation:{run['batch_id']}" if run.get("batch_id") else None
    batch_limit = run.get("batch_workers")
    extra_scopes = []
    if run.get("account_id"):
        extra_scopes.append({"kind": "account", "key": f"{int(run['account_id'])}:{run.get('resource_family') or 'openai_interactive'}", "limit": 1})
        if data.get("registration_completion") and run.get("resource_family") == "registration_completion":
            extra_scopes.append({"kind": "account", "key": f"{int(run['account_id'])}:openai_interactive", "limit": 1})
    if capacity_handler is None:
        with _DISPATCH_HANDLER_LOCK:
            capacity_handler = _DISPATCH_CAPACITY_HANDLERS.get(task_type)
    if capacity_handler is not None:
        key_fn, limit_fn = capacity_handler
        raw = key_fn(run)
        requirements = raw if isinstance(raw, Mapping) else {str(raw): limit_fn(raw)}
        for key, value in requirements.items():
            if str(key).startswith("batch:"):
                batch_limit = int(value)
            else:
                extra_scopes.append({"kind": "resource", "key": f"{task_type}:{key}", "limit": int(value)})
    if data.get("bulk_target_round_id"):
        batch_limit = None
        fixed_scopes = tuple(extra_scopes)
        def managed_scopes(conn):
            managed = conn.managed_batch_limit(int(run["id"]))
            if managed is None:
                raise concurrency.ConcurrencyPolicyError("bulk_ownership_missing", "批量执行归属缺失，暂停新准入")
            return [*fixed_scopes, {"kind": "batch", "key": f"operation:{managed['batch_id']}", "limit": int(managed["desired_workers"])}]
        extra_scopes = fixed_scopes if observation else managed_scopes
    run_id = int(run["id"])
    return dict(
        execution_key=f"operation_run:{run_id}", task_type=classification.key, run_id=run_id,
        batch_key=batch_key, batch_limit=int(batch_limit) if batch_limit is not None else None,
        extra_scopes=extra_scopes,
    )


def admit_operation_run(run: Mapping[str, Any], capacity_handler=None):
    """同事务取得多维许可并认领 Run；worker 只接收已认领上下文。"""
    from core.operations import concurrency

    return concurrency.try_admit_and_claim(
        **_operation_admission_arguments(run,capacity_handler),
        claim=lambda conn,execution_id: conn.claim_operation(
            int(run["id"]),execution_id=execution_id,worker_pid=os.getpid()),
    )


def admit_operation_runs(runs):
    """一组已按顺序预留的受管候选，先登记全部已提交执行再返回。"""
    if not 1 <= len(runs) <= GROUP_LIMIT:
        raise ValueError("集合准入候选数量必须在1到64之间")
    arguments = [_operation_admission_arguments(run, observation=True) for run in runs]
    if len(runs) <= COMPAT_LIMIT:
        return _admit_operation_group(runs, arguments)
    results = []
    try:
        if _wide_group(runs, arguments):
            wide = _admit_operation_group(runs, arguments)
            if wide is not None:
                return wide
        for start in range(0, len(runs), COMPAT_LIMIT):
            end = start + COMPAT_LIMIT
            results.extend(_admit_operation_group(runs[start:end], arguments[start:end]))
    except BaseException as error:
        from core.operations import managed_admission_recovery as recovery
        contexts = [item.context for item in results if item.admitted]
        recovery.retain_contexts(contexts)
        error.execution_contexts = tuple(contexts) + tuple(getattr(error, "execution_contexts", ()))
        raise
    return results


def _admit_operation_group(runs, arguments):
    from core.operations.concurrency_admission_batch import admit_managed_many

    results = admit_managed_many(arguments, worker_pid=os.getpid())
    contexts = [item["admission"].context for item in results if item["admission"].admitted]
    try:
        if any(item.get("retry_small") for item in results):
            if (len(runs) > COMPAT_LIMIT and len(results) == len(runs) and all(
                    set(item) == {"admission", "attempted", "retry_small"}
                    and item["retry_small"] is True and item["attempted"] is False
                    and item["admission"].context is None and not item["admission"].blocked_by for item in results)):
                return None
            raise ValueError("集合准入兼容重试必须由整组无许可回滚标记确认")
        for index, item in enumerate(results):
            if item.get("fallback"):
                result = admit_operation_run(runs[index])
                results[index] = {"admission": result}
                if result.admitted:
                    contexts.append(result.context)
    except BaseException as error:
        from core.operations import managed_admission_recovery as recovery
        recovery.retain_contexts(contexts)
        error.execution_contexts = tuple(contexts) + tuple(getattr(error, "execution_contexts", ()))
        raise
    return [item["admission"] for item in results]


def observe_operation_runs(runs: list[Mapping[str, Any]], capacity_handlers=None):
    """满载候选集合观察，批次约束也在同一只读配置快照内一次定位。"""
    from core.operations import concurrency
    capacity_handlers = capacity_handlers or {}
    requests = [_operation_admission_arguments(run,capacity_handlers.get(str(run.get("task_type") or "")),observation=True) for run in runs]
    managed_ids = [int(run["id"]) for run in runs if (run.get("data") or {}).get("bulk_target_round_id")]
    def prepare_scopes(conn):
        if not managed_ids:
            return {}
        limits = conn.managed_batch_limits(managed_ids)
        result = {}
        for item in requests:
            if item["run_id"] not in managed_ids:
                continue
            managed = limits.get(item["run_id"])
            if managed is None:
                raise concurrency.ConcurrencyPolicyError("bulk_ownership_missing", "批量执行归属缺失，暂停等待观察")
            result[item["execution_key"]] = [*item["extra_scopes"], {"kind": "batch", "key": f"operation:{managed['batch_id']}", "limit": int(managed["desired_workers"])}]
        return result
    return concurrency.observe_waiting_many(requests, prepare_scopes=prepare_scopes)


def observe_operation_run(run: Mapping[str, Any], capacity_handler=None):
    handlers = {str(run.get("task_type") or ""): capacity_handler} if capacity_handler is not None else None
    return observe_operation_runs([run], handlers)[0]


def _participates(execution) -> bool:
    return bool(getattr(execution, "settlement_ticket", None))


def _handoff_execution(execution, *, reason="worker_exit") -> None:
    from core.operations import task_gateway

    if _participates(execution):
        from core.operations import settlement
        settlement.request_release(execution, reason=reason)
    else:
        from core.operations import concurrency
        concurrency.release_execution(execution, reason=reason)
    task_gateway.notify_dispatch()


def execute_admitted(execution, callback: Callable[[], Any]):
    from core.operations import task_gateway

    from core.operations import concurrency, settlement
    from core.runtime.execution_access import scoped_claim_allowed

    participant = _participates(execution)
    callback_started = False
    callback_completed = False
    rolled_back = False
    try:
        with concurrency.execution_scope(execution):
            if not scoped_claim_allowed(execution):
                rolled_back = True
                task_gateway.rollback_admission(execution, reason="runtime_execution_paused")
                return None
            if participant:
                if not settlement.callback_started(execution):
                    return None
                callback_started = True
            result = callback()
            callback_completed = True
            return result
    except Exception:
        callback_completed = False
        if participant and not callback_started and not rolled_back:
            # Scope validation and its first permit heartbeat occur before the
            # business start barrier. They may fail after durable admission,
            # so they own the same exact rollback receipt as submit rejection.
            rolled_back = True
            task_gateway.rollback_admission(execution, reason="execution_scope_entry_failed")
        raise
    finally:
        if participant and callback_started:
            settlement.callback_exited(execution)
        if not rolled_back:
            task_gateway._handoff_execution(execution)
            from core.operations.execution_context import ExecutionContext
            item = getattr(execution, "_settlement_responsibility", None)
            if (callback_completed and type(execution) is ExecutionContext and participant
                    and getattr(item, "execution", None) is execution
                    and getattr(item, "ticket", None) == execution.settlement_ticket
                    and getattr(item, "release_requested", False) is True):
                execution._gateway_exit_handed_off = True


def rollback_admission(execution, *, reason: str = "executor_submit_failed", deadline=None) -> None:
    """Rollback only before callback start; retain original receipt responsibility."""
    from core.operations import task_gateway

    if _participates(execution):
        from core.operations import settlement
        frozen = getattr(execution, "_gateway_rollback_intent", None)
        if frozen is None:
            claimed = execution.claimed_run
            origin = _thaw(execution.settlement_ticket)
            origin.update(lease_requirement="accountless" if not claimed.get("account_id") else "not_acquired",
                          lease_token=None, leases=[])
            frozen = seal_intent(kind="defer", origin=origin, payload={
                "run_id": int(claimed["id"]), "execution_id": execution.execution_id,
                "lease_token": None, "reason": str(reason), "delay_seconds": 0,
                "data": None, "stage": "dispatch", "subtype": "unstarted_rollback",
            })
            execution._gateway_rollback_intent = frozen

        def submit(intent, deadline):
            from core.storage.operations.settlements import submit_intent
            return submit_intent(intent, domain=execution.settlement_domain, deadline=deadline)

        try:
            settlement.settle(execution, frozen, submit, **({"deadline": deadline} if deadline is not None else {}))
        finally:
            # settle owns the unstarted/start barrier and the exit fact; a
            # racing callback must never be marked exited by this caller.
            settlement.request_release(execution, reason=reason)
            task_gateway.notify_dispatch()
        return
    from core.operations import concurrency
    try:
        claimed = execution.claimed_run
        run_id = int(claimed.get("id") or 0)
        if str(execution.execution_key).startswith("operation_dependency:"):
            from core.storage.operations import dependency_handoffs
            dependency_handoffs.requeue_dependency(run_id, permit_id=execution.permit_id,
                execution_id=execution.execution_id, attempts=int(claimed.get("attempts") or 0), reason=reason)
        elif run_id:
            task_gateway._operation().requeue_claimed_run(run_id, execution_id=execution.execution_id,
                                            reason=reason, delay_seconds=0)
    finally:
        concurrency.release_execution(execution, reason=reason)
        task_gateway.notify_dispatch()
