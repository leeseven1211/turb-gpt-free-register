"""Team 固定成员名单的角色调整与逐项恢复。"""
from __future__ import annotations

from datetime import datetime

from core.operations import task_gateway as gateway
from core.operations.phase_reporting import report_phase
from core.operations.runtime import OperationCancelled
from core.teams.errors import TeamError


def _execution():
    from core.teams import execution
    return execution


def _pages(items):
    """业务名单按页保存，避免通用任务诊断列表上限截断固定目标。"""
    return {str(index // 100): items[index:index + 100] for index in range(0, len(items), 100)}


def _members(data):
    pages = data.get("member_pages")
    if isinstance(pages, dict):
        members = [item for page in sorted(pages, key=int) for item in pages[page]]
    else:
        members = list(data.get("members") or [])
    if not members or len(members) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "持久成员名单不完整，请重新提交角色调整。", retryable=True)
    return members


def _fixed_team(data, *, conn=None, for_update=False):
    execution = _execution()
    team = execution._store().get_team(int(data["team_id"]), conn=conn, for_update=for_update)
    execution._required(team, "team_not_found", "Team 不存在")
    if (str(team["workspace_id"]) != str(data["workspace_id"])
            or int(team["manager_account_id"]) != int(data["manager_account_id"])
            or int(team["manager_revision"]) != int(data["manager_revision"])):
        raise TeamError("team_role_change_manager_changed", "管理母号已更换，请按当前母号重新提交角色调整。",
                        retryable=True)
    return team


def _eligible_member(team, member, *, role, fixed_remote_id=None):
    if member is None:
        raise TeamError("team_role_change_member_missing", "目标成员已不存在，请同步名单后重跑。", retryable=True)
    if member.get("membership_state") != "joined" or not member.get("remote_user_id"):
        raise TeamError("team_role_change_member_ineligible", "只有已加入且具有远端成员身份的成员可调整角色。",
                        retryable=True)
    if fixed_remote_id is not None and str(member["remote_user_id"]) != str(fixed_remote_id):
        raise TeamError("team_role_change_target_changed", "目标成员远端身份已变化，请重新选定成员。",
                        retryable=True)
    if role != "owner" and member.get("account_id") == int(team["manager_account_id"]):
        raise TeamError("team_role_change_manager_demotion", "请先更换管理母号，再降低当前母号的角色。",
                        retryable=True)
    return member


def enqueue_member_roles(conn, team_id, payload, request_key):
    """在受理事务内保存准确成员身份与原管理配置版本。"""
    execution = _execution()
    store = execution._store()
    team = store.get_team(int(team_id), for_update=True, conn=conn)
    execution._required(team, "team_not_found", "Team 不存在")
    members = []
    for member_id in dict.fromkeys(payload["member_ids"]):
        member = _eligible_member(
            team, store.get_member(team_id, int(member_id), conn=conn), role=payload["role"],
        )
        members.append({"member_id": int(member["id"]), "remote_user_id": str(member["remote_user_id"])})
    return execution.enqueue_operation(conn, "team_member_roles", {
        "team_id": int(team_id), "workspace_id": team["workspace_id"],
        "manager_account_id": int(team["manager_account_id"]),
        "manager_revision": int(team["manager_revision"]), "role": payload["role"], "member_pages": _pages(members),
        "requested_count": len(payload["member_ids"]), "unique_count": len(members),
        "request_key": request_key, "source_id": f"team:member-roles:{team_id}:{request_key}",
    })


def execute_member_roles(context):
    execution = _execution()
    if context.account_id is not None:
        return _execute_member(context)
    data = execution._data(context)
    try:
        context.checkpoint()
        _fixed_team(data)
        return _coordinate_members(context, data)
    except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
        raise
    except Exception as exc:
        return execution._failure(context, exc, "manager_verify")


def _coordinate_members(context, data):
    execution = _execution()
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
        submitted = execution.enqueue_operation(None, "team_member_roles", payload)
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
    from psycopg.rows import dict_row

    execution = _execution()
    with execution._store().transaction() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT t.id AS task_id,t.data->'member'->>'member_id' AS member_id,"
            f"r.id AS run_id,r.status,r.result_summary,r.error_code "
            f"FROM {execution._operation_table('operation_tasks')} t "
            f"JOIN {execution._operation_table('operation_runs')} r ON r.id=t.last_run_id "
            "WHERE t.parent_task_id=%s AND t.task_type='team_member_roles' "
            "AND t.data->>'coordinator_run_id'=%s ORDER BY t.id",
            (int(task_id), str(round_run_id)),
        )
        rows = cur.fetchall()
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
        "unique_count": len(items), "success_count": success, "failed_count": failed, "item_pages": _pages(items),
    }
    if failed:
        summary["error_code"] = next(
            (item["error_code"] for item in items if item["status"] != "success" and item.get("error_code")),
            "team_role_change_unconfirmed",
        )
        summary["stage"] = "role_change"
    status = "success" if not failed else ("partial_success" if success else "failed")
    message = f"成员角色调整完成，成功 {success} 位，失败 {failed} 位"
    observation = _execution().diagnostics.member_observation(task_id, round_id, items, kind="team_member_roles",
                                                             data=data)
    return gateway.OperationResult(status, summary, message, message if failed else None, diagnostic=observation)


def _execute_member(context):
    execution = _execution()
    data = execution._data(context)
    fixed = data["member"]
    stage = "manager_verify"
    remote_started = False
    remote_confirmed = False
    remote_returned = False
    request_id = f"team-member-role:{context.run_id}"
    with context.lease(resource_family=execution.RESOURCE_FAMILY, scope_kind="final"):
        try:
            context.checkpoint()
            team = _fixed_team(data)
            if int(context.account_id) != int(data["manager_account_id"]):
                raise TeamError("team_role_change_manager_changed", "角色调整的管理母号身份不符。", retryable=True)
            context.report(stage=stage, state="running", message="正在核验原管理母号与目标工作区")
            stage = "state_check"
            report_phase(context.report, stage=stage, state="running", message="正在核验固定成员身份与角色调整条件")
            _eligible_member(team, execution._store().get_member(team["id"], int(fixed["member_id"])),
                             role=data["role"], fixed_remote_id=fixed["remote_user_id"])
            stage = "role_change"
            context.report(stage=stage, state="running", message="正在回读并调整指定成员角色")
            context.remote_request_started("team_member_role", request_id=request_id, detail={
                "team_id": team["id"], "workspace_id": data["workspace_id"],
                "manager_account_id": context.account_id, "manager_revision": data["manager_revision"],
                "member_id": fixed["member_id"], "remote_user_id": fixed["remote_user_id"], "role": data["role"],
            })
            remote_started = True
            result = execution.remote_adapter().change_member_role(
                context.account_id, data["workspace_id"], fixed["remote_user_id"], data["role"],
            )
            remote_returned = True
            if (str(result.get("remote_user_id")) != str(fixed["remote_user_id"])
                    or result.get("role") != data["role"] or result.get("verified") is not True):
                raise TeamError("team_role_change_unconfirmed", "远端成员角色尚未回读确认，可重跑继续核验。",
                                retryable=True)
            checked_at = result.get("checked_at")
            checked = datetime.fromisoformat(str(checked_at).replace("Z", "+00:00"))
            if checked.tzinfo is None:
                raise TeamError("team_role_change_receipt_missing", "角色核验回执缺少有效时间。", retryable=True)
            remote_confirmed = True
            context.remote_request_receipt(
                outcome="local_commit_required", receipt_state="local_commit_required", request_id=request_id,
                detail={"remote_result_confirmed": True},
            )
            # 远端角色已确认，新增诊断不得中断后续本地写回。
            report_phase(context.report, non_interrupting=True, stage="manager_verify", state="success",
                         message="原管理母号与目标工作区已核验")
            report_phase(context.report, non_interrupting=True, stage="state_check", state="success",
                         message="固定成员身份与角色调整条件已核验")
            report_phase(context.report, non_interrupting=True, stage="role_change", state="success",
                         message="指定成员的远端角色已回读确认")
            stage = "persist"
            report_phase(context.report, non_interrupting=True, stage=stage, state="running",
                         message="正在保存成员角色回执并核对本地写回")
            _persist_member_receipt(context, data, fixed, result)
            context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed", request_id=request_id,
                                           detail={"remote_result_confirmed": True,
                                                   "local_business_writeback_confirmed": True,
                                                   "local_readback_confirmed": True})
            context.report(stage=stage, state="success", message="远端角色已确认并保存")
            return execution._success({
                "team_id": team["id"], "member_id": fixed["member_id"], "role": data["role"],
            }, message="成员角色调整完成", stage=stage, action_fact=execution.diagnostics.action(
                "team_member_role", request_id, submitted=True, response="received", business="confirmed_success",
                local="saved"))
        except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            code = str(getattr(exc, "code", ""))
            rejected = code in {
                "team_role_change_owner_required", "team_role_change_member_missing",
                "team_role_change_members_incomplete", "team_role_change_too_early",
                "team_role_change_last_owner", "team_role_change_manager_demotion", "team_role_change_rate_limited",
                "team_permission_denied", "team_workspace_unavailable", "team_auth_required",
                "team_workspace_deactivated", "account_identity_changed",
                "team_remote_http_failed", "parameter_invalid",
            }
            if remote_started and not remote_confirmed:
                context.remote_request_receipt(
                    outcome="rejected" if rejected else "unknown",
                    receipt_state="rejected" if rejected else "unknown", request_id=request_id,
                    detail={"error_code": code or "team_role_change_unconfirmed"},
                )
            fact = execution.diagnostics.failed_action("team_member_role", request_id, exc,
                started=remote_started, returned=remote_returned, confirmed=remote_confirmed, rejected=rejected,
                local="save_failed" if stage == "persist" else None)
            return execution._failure(context, exc, stage, data={"member_id": fixed["member_id"]}, action_fact=fact,
                                      remote_started=remote_started and not rejected)


def _persist_member_receipt(context, data, fixed, result):
    execution = _execution()
    store = execution._store()
    with store.transaction() as conn:
        execution._validate_gateway_fence(context, conn)
        store.save_execution_receipt(
            int(data["team_id"]), request_key=f"member-role:{context.run_id}:{context.execution_id}",
            workspace_id=data["workspace_id"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), execution_fence=context.run_id,
            kind="member_role", facts={**result, "member_id": fixed["member_id"],
                                       "observed_at": result["checked_at"],
                                       "run_id": context.run_id, "execution_id": context.execution_id}, conn=conn,
        )
    with store.transaction() as conn:
        execution._validate_gateway_fence(context, conn)
        team = _fixed_team(data, conn=conn, for_update=True)
        _eligible_member(team, store.get_member(int(data["team_id"]), int(fixed["member_id"]),
                                               conn=conn, for_update=True),
                         role=data["role"], fixed_remote_id=fixed["remote_user_id"])
        saved = store.apply_member_role_receipt(
            int(data["team_id"]), int(fixed["member_id"]), remote_user_id=fixed["remote_user_id"],
            role=data["role"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), workspace_id=data["workspace_id"],
            checked_at=result["checked_at"], task_id=context.task_id, run_id=context.run_id, conn=conn,
        )
        if saved.get("role") != data["role"] or saved.get("remote_user_id") != fixed["remote_user_id"]:
            raise TeamError("team_save_failed", "角色事实本地读回尚未确认，可重跑继续核验。", retryable=True)


def retry_member_roles(task, *, request_key):
    """人工重跑保留原固定名单，每位成员重新核对远端事实。"""
    from core.teams import service

    execution = _execution()
    task_id = int(task["id"])

    def action(conn):
        from psycopg.rows import dict_row
        service._team_or_error(task.get("team_id") or task["data"]["team_id"], conn=conn, for_update=True)
        with conn.cursor(row_factory=dict_row) as cur:
            cur.execute(f"SELECT * FROM {execution._operation_table('operation_tasks')} WHERE id=%s FOR UPDATE",
                        (task_id,))
            current = dict(cur.fetchone())
            cur.execute(f"SELECT * FROM {execution._operation_table('operation_runs')} WHERE id=%s",
                        (current["last_run_id"],))
            run = dict(cur.fetchone())
        if run["status"] in execution._ACTIVE:
            return {"accepted": True, "reused": True, "task_id": task_id,
                    "run_id": int(run["id"]), "status": run["status"]}
        retried = execution._operations().retry_runtime_task(
            task_id, trigger="manual_retry", expected_previous_run_id=int(run["id"]),
            data={"role_ordinal": 0, "role_round_run_id": None, "role_child_task_id": None, "role_child_run_id": None},
            conn=conn,
        )
        return {"accepted": True, "reused": False, "task_id": task_id,
                "run_id": int(retried["id"]), "status": "queued"}

    return service._write(f"/api/operations/{task_id}/retry", {"task_id": str(task_id)},
                          request_key, 202, action)
