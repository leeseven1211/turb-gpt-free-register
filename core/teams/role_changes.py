"""受理和协调 Team 固定成员名单的角色调整任务。"""
from __future__ import annotations

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.storage.teams.member_actions import read_member_runs
from core.teams import execution_common as execution, role_change_member
from core.teams.errors import TeamError
from core.teams.member_actions import member_pages, retry_member_action
from core.teams.submission import enqueue_operation


def _members(data):
    pages = data.get("member_pages")
    if isinstance(pages, dict):
        members = [item for page in sorted(pages, key=int) for item in pages[page]]
    else:
        members = list(data.get("members") or [])
    if not members or len(members) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "持久成员名单不完整，请重新提交角色调整。", retryable=True)
    return members


def enqueue_member_roles(conn, team_id, payload, request_key):
    """在受理事务内保存准确成员身份与原管理配置版本。"""
    store = execution._store()
    team = store.get_team(int(team_id), for_update=True, conn=conn)
    execution._required(team, "team_not_found", "Team 不存在")
    members = []
    for member_id in dict.fromkeys(payload["member_ids"]):
        member = role_change_member._eligible_member(
            team, store.get_member(team_id, int(member_id), conn=conn), role=payload["role"],
        )
        members.append({"member_id": int(member["id"]), "remote_user_id": str(member["remote_user_id"])})
    return enqueue_operation(conn, "team_member_roles", {
        "team_id": int(team_id), "workspace_id": team["workspace_id"],
        "manager_account_id": int(team["manager_account_id"]),
        "manager_revision": int(team["manager_revision"]), "role": payload["role"], "member_pages": member_pages(members),
        "requested_count": len(payload["member_ids"]), "unique_count": len(members),
        "request_key": request_key, "source_id": f"team:member-roles:{team_id}:{request_key}",
    })


def execute_member_roles(context):
    if context.account_id is not None:
        return role_change_member._execute_member(context)
    data = execution._data(context)
    try:
        context.checkpoint()
        role_change_member._fixed_team(data)
        return _coordinate_members(context, data)
    except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
        raise
    except Exception as exc:
        return execution._failure(context, exc, "manager_verify")


def _coordinate_members(context, data):
    members = _members(data)
    ordinal = int(data.get("role_ordinal") or 0)
    round_run_id = int(data.get("role_round_run_id") or context.run_id)
    child_id = data.get("role_child_run_id")
    child = execution._operations().get_run(int(child_id)) if child_id else None
    if child and execution._restart_recoverable(child):
        retried = execution._retry_child_after_interrupt(child)
        if retried is None:
            return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account",
                                 stage="manager_verify")
        return context.defer(delay_seconds=0, reason="waiting_child", stage="role_change", data={
            "role_child_task_id": int(child["task_id"]), "role_child_run_id": int(retried["id"]),
        })
    if child and child["status"] in execution._ACTIVE:
        return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="role_change")
    if child:
        ordinal += 1
    if ordinal == len(members):
        return _aggregate_result(data, _result_items(context.task_id, round_run_id),
                                 task_id=context.task_id, round_id=round_run_id)
    fixed = members[ordinal]
    payload = {
        **{key: data[key] for key in (
            "team_id", "workspace_id", "manager_account_id", "manager_revision", "role",
        )},
        "identity_child": True, "member": fixed, "parent_task_id": context.task_id,
        "coordinator_task_id": context.task_id, "coordinator_run_id": round_run_id,
        "source_id": f"team:member-role:{round_run_id}:{fixed['member_id']}",
        "request_key": f"team:member-role:{round_run_id}:{fixed['member_id']}",
    }
    try:
        submitted = enqueue_operation(None, "team_member_roles", payload)
    except TeamError as exc:
        if exc.code != "team_account_busy":
            raise
        return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account", stage="manager_verify")
    context.report(stage="role_change", state="running", message=f"正在处理第 {ordinal + 1} / {len(members)} 位成员")
    return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="role_change", data={
        "role_ordinal": ordinal, "role_round_run_id": round_run_id,
        "role_child_task_id": int(submitted["task_id"]), "role_child_run_id": int(submitted["run_id"]),
    })


def _result_items(task_id, round_run_id):
    """逐项结果读取真实子任务，仅在本轮结束时聚合一次。"""
    with execution._store().transaction() as conn:
        rows = read_member_runs(conn, task_id, round_run_id, task_type="team_member_roles")
    return [{
        "member_id": int(row["member_id"]), "task_id": int(row["task_id"]), "run_id": int(row["run_id"]),
        "status": execution._public_execution_status(row["status"]),
        "error_code": (row.get("result_summary") or {}).get("error_code")
                      or (row.get("result_summary") or {}).get("cause_code") or row.get("error_code"),
    } for row in rows]


def _aggregate_result(data, items, *, task_id=None, round_id=None):
    if len(items) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "角色调整子任务结果不完整，请重跑继续核验。", retryable=True)
    success = sum(item["status"] == "success" for item in items)
    failed = len(items) - success
    summary = {
        "team_id": int(data["team_id"]), "role": data["role"], "requested_count": data["requested_count"],
        "unique_count": len(items), "success_count": success, "failed_count": failed, "item_pages": member_pages(items),
    }
    if failed:
        summary["error_code"] = next(
            (item["error_code"] for item in items if item["status"] != "success" and item.get("error_code")),
            "team_role_change_unconfirmed",
        )
        summary["stage"] = "role_change"
    status = "success" if not failed else ("partial_success" if success else "failed")
    message = f"成员角色调整完成，成功 {success} 位，失败 {failed} 位"
    observation = execution.diagnostics.member_observation(task_id, round_id, items, kind="team_member_roles",
                                                             data=data)
    return gateway.OperationResult(status, summary, message, message if failed else None, diagnostic=observation)


def retry_member_roles(task, *, request_key):
    """人工重跑保留原固定名单，每位成员重新核对远端事实。"""
    return retry_member_action(
        task, request_key=request_key,
        reset_data={"role_ordinal": 0, "role_round_run_id": None, "role_child_task_id": None, "role_child_run_id": None},
    )
