"""已派发 Codex 授权 Run 的准入与终态回读。"""
from __future__ import annotations

from core.operations import task_gateway
from core.storage.operations import runtime as operation_task_store


def execute_run(run_id: int, execute_claimed) -> dict:
    from core.operations import concurrency

    execution = concurrency.current_execution()
    if execution is None:
        run = operation_task_store.get_run(int(run_id))
        if not run:
            return {"status": "not_claimed", "run_id": run_id}
        admission = task_gateway.admit_operation_run(run)
        if not admission.admitted:
            return {"status": "queued", "run_id": run_id, "blocked_by": list(admission.blocked_by)}
        return task_gateway.execute_admitted(admission.context, lambda: execute_run(run_id, execute_claimed))
    if int(execution.claimed_run.get("id") or 0) != int(run_id) or not concurrency.validate_execution(execution):
        return {"status": "fenced", "run_id": run_id, "reason": "permit_owner_lost"}
    if execution.claimed_run.get("_deactivated_before_execution"):
        context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
        context.finish(status="deactivated", message="账号已确认停用，队列任务未执行",
                       result_summary={"status": "deactivated", "reason": "account_deactivated_before_execution"})
        return {"status": "deactivated", "run_id": run_id}
    return execute_claimed(run_id, execution)


def execute_with_storage_scope(run_id: int, execution, execute_claimed_with_context) -> dict:
    context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
    with context.storage_scope():
        result = execute_claimed_with_context(run_id, execution, context)
    if context.last_result is not None:
        actual = context.last_result
        status = "attention_required" if actual.status == "request_unknown" else actual.status
        result = {**result, "status": status, "ok": status == "success"}
        if actual.message:
            result["message"] = actual.message
        if actual.error:
            result["error"] = actual.error
    return result
