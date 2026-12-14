"""受理并协调使用管理母号移出固定成员名单的持久任务。"""
from __future__ import annotations

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.storage.teams.member_actions import read_member_runs
from core.teams import execution_common as execution, member_remove
from core.teams.errors import TeamError
from core.teams.member_actions import member_pages, retry_member_action
from core.teams.submission import enqueue_operation


def enqueue_member_removals(conn, team_id, payload, request_key):
    store = execution._store()
    team = store.get_team(int(team_id), for_update=True, conn=conn)
    execution._required(team, "team_not_found", "Team 不存在")
    members = []
    for member_id in dict.fromkeys(payload["member_ids"]):
        member = member_remove._member(team, store.get_member(team_id, int(member_id), conn=conn), submitting=True)
        members.append({"member_id": int(member["id"]), "account_id": member.get("account_id"),
            "remote_user_id": str(member["remote_user_id"]), "email": str(member.get("email") or "").strip().casefold()})
    return enqueue_operation(conn, "team_member_remove", {
        "team_id": int(team_id), "workspace_id": team["workspace_id"],
        "manager_account_id": int(team["manager_account_id"]), "manager_revision": int(team["manager_revision"]),
        "member_pages": member_pages(members), "requested_count": len(payload["member_ids"]), "unique_count": len(members),
        "request_key": request_key, "source_id": f"team:member-removals:{team_id}:{request_key}",
    })


def execute_member_removals(context):
    data = execution._data(context)
    if data.get("identity_child") is True:
        if data.get("preflight_error"):
            error = data["preflight_error"]
            return execution._failure(context, TeamError(error["code"], error["message"], retryable=True),
                                      "manager_verify", data={"member_id": data["member"]["member_id"]})
        return member_remove._execute_member(context, data)
    try:
        context.checkpoint()
        member_remove._team(data)
        return _coordinate(context, data)
    except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
        raise
    except Exception as exc:
        return execution._failure(context, exc, "manager_verify")


def _coordinate(context, data):
    members = [item for page in sorted(data["member_pages"], key=int) for item in data["member_pages"][page]]
    if not members or len(members) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "移出任务的固定名单不完整。", retryable=True)
    ordinal = int(data.get("remove_ordinal") or 0)
    round_id = int(data.get("remove_round_run_id") or context.run_id)
    child_id = data.get("remove_child_run_id")
    child = execution._operations().get_run(int(child_id)) if child_id else None
    if child and execution._restart_recoverable(child):
        try:
            retried = execution._retry_child_after_interrupt(child)
        except ValueError as exc:
            if "账号已废号" not in str(exc):
                raise
            child = None
        else:
            if retried is None:
                return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account", stage="manager_verify")
            return context.defer(delay_seconds=0, reason="waiting_child", stage="member_remove", data={
                "remove_child_task_id": int(child["task_id"]), "remove_child_run_id": int(retried["id"]),
            })
    if child and child["status"] in execution._ACTIVE:
        return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="member_remove")
    if child:
        ordinal += 1
    if ordinal == len(members):
        return _aggregate(context.task_id, round_id, data)
    fixed = members[ordinal]
    payload = {
        **{key: data[key] for key in ("team_id", "workspace_id", "manager_account_id", "manager_revision")},
        "member": fixed, "member_id": fixed["member_id"], "identity_child": True, "parent_task_id": context.task_id,
        "coordinator_task_id": context.task_id, "coordinator_run_id": round_id,
        "source_id": f"team:member-remove:{round_id}:{fixed['member_id']}",
        "request_key": f"team:member-remove:{round_id}:{fixed['member_id']}",
    }
    try:
        submitted = enqueue_operation(None, "team_member_remove", payload)
    except TeamError as exc:
        if exc.code == "team_account_busy":
            return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account", stage="manager_verify")
        current = execution._store().get_member(int(data["team_id"]), int(fixed["member_id"]))
        reusable = member_remove._receipt_to_reuse(execution._store(), data, fixed, current) if current else None
        if reusable and exc.code in {"account_not_found", "account_deactivated"}:
            payload["local_reconcile_only"] = True
            payload["source_id"] += ":local-reconcile"
        else:
            code = "team_member_remove_manager_unavailable" if exc.code in {"account_not_found", "account_deactivated"} else str(exc.code)
            payload["preflight_error"] = {"code": code, "message": exc.message}
            payload["source_id"] += ":preflight"
        submitted = enqueue_operation(None, "team_member_remove", payload)
    context.report(stage="member_remove", state="running", message=f"正在移出第 {ordinal + 1} / {len(members)} 位成员")
    return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="member_remove", data={
        "remove_ordinal": ordinal, "remove_round_run_id": round_id,
        "remove_child_task_id": int(submitted["task_id"]), "remove_child_run_id": int(submitted["run_id"]),
    })


def _aggregate(task_id, round_id, data):
    with execution._store().transaction() as conn:
        rows = read_member_runs(conn, task_id, round_id, task_type="team_member_remove")
    by_member = {}
    for row in rows:
        result = dict(row.get("result_summary") or {})
        by_member[int(row["member_id"])] = {
            "member_id": int(row["member_id"]), "task_id": int(row["task_id"]), "run_id": int(row["run_id"]),
            "status": execution._public_execution_status(row["status"]),
            "remote_removed": result.get("remote_removed") is True,
            "local_binding_released": result.get("local_binding_released") is True,
            "error_code": result.get("error_code") or result.get("cause_code") or row.get("error_code"),
        }
    items = list(by_member.values())
    if len(items) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "移出子任务结果不完整，请重跑核对。", retryable=True)
    success = sum(item["status"] == "success" for item in items)
    partial = sum(item["status"] == "partial_success" for item in items)
    failed = len(items) - success - partial
    status = "success" if success == len(items) else ("partial_success" if success or partial else "failed")
    summary = {"team_id": int(data["team_id"]), "requested_count": int(data["requested_count"]),
        "unique_count": len(items), "success_count": success, "partial_count": partial, "failed_count": failed,
        "item_pages": member_pages(items)}
    if status != "success":
        summary.update(stage="member_remove", error_code=next(
            (item["error_code"] for item in items if item["status"] != "success" and item.get("error_code")),
            "team_member_remove_unconfirmed"))
    message = f"成员移出处理完成，成功 {success} 位，部分完成 {partial} 位，失败 {failed} 位"
    observation = execution.diagnostics.member_observation(task_id, round_id, items, kind="team_member_remove", data=data)
    return gateway.OperationResult(status, summary, message, message if status != "success" else None, diagnostic=observation)


def retry_member_removals(task, *, request_key):
    return retry_member_action(task, request_key=request_key, reset_data={
        "remove_ordinal": 0, "remove_round_run_id": None, "remove_child_task_id": None, "remove_child_run_id": None})
