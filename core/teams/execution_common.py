"""Team 任务的共享执行上下文、围栏与结果分类。"""
from __future__ import annotations

from collections.abc import Mapping

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.storage.teams import execution_tasks as task_storage
from core.teams import diagnostics
from core.teams.errors import TeamError

SOURCE_SYSTEM = "team_management"
RESOURCE_FAMILY = "openai_interactive"
TASK_TYPES = (
    "team_probe", "team_sync", "team_reverify", "team_join_request",
    "team_join", "team_invite", "team_accept", "team_outbox_drain", "team_member_roles", "team_member_leave",
    "team_member_remove",
)
_ACTIVE = frozenset({"queued", "running", "waiting", "cancelling", "settling", "stopping"})
_WAIT_SECONDS = 2


def _store():
    from core.storage.teams import repository
    return repository


def _operations():
    from core.storage.operations import store
    return store


def remote_adapter():
    """远端适配器只读取账号材料，工作区会话由本模块独立保存。"""
    from core.teams.remote import TeamRemoteAdapter
    return TeamRemoteAdapter()


def _data(context) -> dict:
    value = context.run.get("data")
    return dict(value) if isinstance(value, Mapping) else {}


def _required(row, code, message):
    if not row:
        raise TeamError(code, message, status=404)
    return row


def _team(team_id, *, conn=None):
    return _required(_store().get_team(int(team_id), conn=conn),
                     "team_not_found", "Team 不存在")


def _lock_parent_chain(conn, task_id):
    """创建后续任务与停止请求按同一父链 Run 行锁串行。"""
    parents = task_storage.lock_parent_runs(conn, task_id)
    if any(row["cancel_requested_at"] is not None or row["status"] in {"cancelled", "stopped"}
           for row in parents):
        raise OperationCancelled("Team 父任务已停止，后续子动作未创建")


def _public_execution_status(status):
    return "failed" if status in {"attention_required", "request_unknown"} else str(status)


def _error_info(exc, stage):
    from core.operations.error_labels import label_for_code
    from core.storage.runtime_config import RuntimeConfigStoreError
    import psycopg

    if isinstance(exc, RuntimeConfigStoreError):
        code = "team_save_failed"
    elif isinstance(exc, psycopg.Error):
        code = "team_store_unavailable"
    else:
        code = str(getattr(exc, "code", "") or "team_execution_failed")
    message = label_for_code("code", code) or f"Team {stage} 阶段未完成（{type(exc).__name__}）"
    info = {"code": code, "message": message[:1000], "stage": stage,
            "retryable": bool(getattr(exc, "retryable", True))}
    details = getattr(exc, "details", None)
    details = details if isinstance(details, dict) else {}
    diagnostics = {key: details[key] for key in (
        "request_method", "request_path", "failure_kind", "exception_type",
        "response_observed", "http_status", "curl_error_code", "remote_code",
    ) if key in details}
    http_status = getattr(exc, "http_status", None)
    if isinstance(http_status, int) and not isinstance(http_status, bool):
        diagnostics["http_status"] = http_status
    if diagnostics:
        info["request_diagnostics"] = diagnostics
    for key in ("cause_code", "auth_stage"):
        if isinstance(details.get(key), str):
            info[key] = details[key]
    if isinstance(details.get("auth_diagnostics"), dict):
        info["auth_diagnostics"] = dict(details["auth_diagnostics"])
    if isinstance(details.get("auth_attempts"), list):
        info["auth_attempts"] = [dict(item) for item in details["auth_attempts"] if isinstance(item, dict)]
    return info


def _failure(context, exc, stage, *, data=None, remote_started=False, joined=False, action_fact=None):
    info = _error_info(exc, stage)
    values = dict(data or {})
    values.update(error_code=info["code"], stage=stage, error_info=info,
                  exception_type=type(exc).__name__)
    details = {key: info[key] for key in (
        "request_diagnostics", "cause_code", "auth_stage", "auth_diagnostics", "auth_attempts",
    ) if key in info}
    values.update(details)
    if joined:
        values["membership_state"] = "joined"
    detail = {"error_code": info["code"], "exception_type": type(exc).__name__}
    detail.update(details)
    context.report(stage=stage, state="failed", message=info["message"], detail=detail)
    observation = diagnostics.failure(info, stage, exception=exc, action=action_fact)
    if remote_started:
        return gateway.OperationResult.request_unknown(info["message"], values, diagnostic=observation)
    if joined:
        return gateway.OperationResult("partial_success", values, info["message"], info["message"], diagnostic=observation)
    return gateway.OperationResult.failed(info["message"], values, diagnostic=observation)


def _known_remote_rejection(exc):
    return str(getattr(exc, "code", "")) in {
        "team_invite_rejected", "team_invite_rate_limited", "team_permission_denied",
        "team_workspace_unavailable", "team_workspace_mismatch", "team_invite_unsupported",
        "team_accept_unsupported", "team_invitation_expired", "team_invitation_revoked",
        "parameter_invalid", "missing_auth_materials",
    }


def _success(summary, *, message, stage=None, action_fact=None):
    return gateway.OperationResult.success(summary, message=message,
                                          diagnostic=diagnostics.completed(stage, action_fact=action_fact))


def _validate_gateway_fence(context, conn):
    task_storage.validate_gateway_fence(context, conn)


def _retry_child_after_interrupt(child):
    from psycopg.errors import UniqueViolation
    try:
        task = _operations().get_task(int(child["task_id"])) or {}
        with _store().transaction() as conn:
            if task.get("parent_task_id"):
                _lock_parent_chain(conn, int(task["parent_task_id"]))
            return _operations().retry_runtime_task(
                int(child["task_id"]), trigger="startup_recovery",
                expected_previous_run_id=int(child["id"]), conn=conn,
            )
    except UniqueViolation as exc:
        if str(getattr(exc.diag, "constraint_name", "")) == "uq_operation_runs_active_account_family":
            return None
        raise


def _restart_recoverable(run):
    summary = run.get("result_summary") or {}
    return (run["status"] == "interrupted" or
            (run["status"] == "attention_required"
             and (summary.get("cause_code") == "worker_interrupted"
                  or summary.get("recovery_reason") == "worker_restart")))
