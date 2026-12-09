"""成员使用自己的账号退出固定工作区，并保存逐项退出与本地释放结果。"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime

from core.auth.state_machine import CancellationRequested
from core.operations import task_gateway as gateway
from core.operations.phase_reporting import report_phase
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.teams.errors import TeamError
from core.teams.role_changes import _pages


def _execution():
    from core.teams import execution
    return execution


def _team(data, *, conn=None, for_update=False):
    execution = _execution()
    team = execution._store().get_team(int(data["team_id"]), conn=conn, for_update=for_update)
    execution._required(team, "team_not_found", "Team 不存在")
    if str(team["workspace_id"]) != str(data["workspace_id"]):
        raise TeamError("team_workspace_mismatch", "退出任务的工作区身份已变化。", retryable=True)
    return team


def _member(team, member, *, fixed=None, check_manager=False):
    if member is None:
        raise TeamError("team_member_leave_member_missing", "目标成员已不存在。", retryable=True)
    if not member.get("account_id"):
        raise TeamError("team_member_leave_unlinked", "成员未关联本地账号，无法自行退出。", retryable=True)
    if not member.get("remote_user_id") or member.get("membership_state") not in {"joined", "left"}:
        raise TeamError("team_member_leave_ineligible", "成员缺少可确认的工作区身份。", retryable=True)
    if fixed and (int(member["account_id"]) != int(fixed["account_id"])
                  or str(member["remote_user_id"]) != str(fixed["remote_user_id"])):
        raise TeamError("team_member_leave_target_changed", "成员账号或远端身份已变化，请重新选择。", retryable=True)
    if check_manager and int(member["account_id"]) == int(team["manager_account_id"]):
        raise TeamError("team_member_leave_manager", "请先更换管理母号，再让原母号自行退出。", retryable=True)
    return member


def enqueue_member_leaves(conn, team_id, payload, request_key):
    execution = _execution()
    store = execution._store()
    team = store.get_team(int(team_id), for_update=True, conn=conn)
    execution._required(team, "team_not_found", "Team 不存在")
    members = []
    for member_id in dict.fromkeys(payload["member_ids"]):
        member = _member(team, store.get_member(team_id, int(member_id), conn=conn), check_manager=True)
        members.append({"member_id": int(member["id"]), "account_id": int(member["account_id"]),
                        "remote_user_id": str(member["remote_user_id"])})
    return execution.enqueue_operation(conn, "team_member_leave", {
        "team_id": int(team_id), "workspace_id": team["workspace_id"],
        "manager_account_id": int(team["manager_account_id"]), "manager_revision": int(team["manager_revision"]),
        "member_pages": _pages(members), "requested_count": len(payload["member_ids"]), "unique_count": len(members),
        "request_key": request_key, "source_id": f"team:member-leaves:{team_id}:{request_key}",
    })


def execute_member_leaves(context):
    execution = _execution()
    data = execution._data(context)
    if data.get("identity_child") is True:
        if data.get("preflight_error"):
            error = data["preflight_error"]
            return execution._failure(context, TeamError(error["code"], error["message"], retryable=True),
                                      "member_auth", data={"member_id": data["member"]["member_id"]})
        return _execute_member(context, data)
    try:
        context.checkpoint()
        _team(data)
        return _coordinate(context, data)
    except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
        raise
    except Exception as exc:
        return execution._failure(context, exc, "state_check")


def _coordinate(context, data):
    execution = _execution()
    members = [item for page in sorted(data["member_pages"], key=int) for item in data["member_pages"][page]]
    if len(members) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "退出任务的固定名单不完整。", retryable=True)
    ordinal = int(data.get("leave_ordinal") or 0)
    round_id = int(data.get("leave_round_run_id") or context.run_id)
    child_id = data.get("leave_child_run_id")
    child = execution._operations().get_run(int(child_id)) if child_id else None
    if child and execution._restart_recoverable(child):
        try:
            retried = execution._retry_child_after_interrupt(child)
        except ValueError as exc:
            if "账号已废号" not in str(exc):
                raise
            # 原账号已停用时，新建无认证的本地回执修复项，保留原子任务历史。
            child = None
        else:
            if retried is None:
                return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account", stage="member_auth")
            return context.defer(delay_seconds=0, reason="waiting_child", stage="member_leave", data={
                "leave_child_task_id": int(child["task_id"]), "leave_child_run_id": int(retried["id"]),
            })
    if child and child["status"] in execution._ACTIVE:
        return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="member_leave")
    if child:
        ordinal += 1
    if ordinal == len(members):
        return _aggregate(context.task_id, round_id, data)
    fixed = members[ordinal]
    payload = {
        **{key: data[key] for key in ("team_id", "workspace_id", "manager_account_id", "manager_revision")},
        "account_id": fixed["account_id"], "member": fixed, "identity_child": True,
        "parent_task_id": context.task_id, "coordinator_task_id": context.task_id, "coordinator_run_id": round_id,
        "source_id": f"team:member-leave:{round_id}:{fixed['member_id']}",
        "request_key": f"team:member-leave:{round_id}:{fixed['member_id']}",
    }
    try:
        submitted = execution.enqueue_operation(None, "team_member_leave", payload)
    except TeamError as exc:
        if exc.code == "team_account_busy":
            return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_account", stage="member_auth")
        current_member = execution._store().get_member(int(data["team_id"]), int(fixed["member_id"]))
        reusable = (_receipt_to_reuse(execution._store(), data, fixed, current_member)
                    if current_member else None)
        if reusable and exc.code in {"account_not_found", "account_deactivated"}:
            payload["local_reconcile_only"] = True
            payload["source_id"] += ":local-reconcile"
        else:
            code = ("team_member_leave_actor_unavailable" if exc.code in {"account_not_found", "account_deactivated"}
                    else str(exc.code))
            payload["preflight_error"] = {"code": code, "message": exc.message}
            payload["source_id"] += ":preflight"
        submitted = execution.enqueue_operation(None, "team_member_leave", payload)
    context.report(stage="member_leave", state="running", message=f"正在处理第 {ordinal + 1} / {len(members)} 位成员")
    return context.defer(delay_seconds=execution._WAIT_SECONDS, reason="waiting_child", stage="member_leave", data={
        "leave_ordinal": ordinal, "leave_round_run_id": round_id,
        "leave_child_task_id": int(submitted["task_id"]), "leave_child_run_id": int(submitted["run_id"]),
    })


def _aggregate(task_id, round_id, data):
    from psycopg.rows import dict_row

    execution = _execution()
    with execution._store().transaction() as conn, conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            f"SELECT t.id AS task_id,t.data->'member'->>'member_id' AS member_id,"
            f"r.id AS run_id,r.status,r.result_summary,r.error_code "
            f"FROM {execution._operation_table('operation_tasks')} t "
            f"JOIN {execution._operation_table('operation_runs')} r ON r.id=t.last_run_id "
            "WHERE t.parent_task_id=%s AND t.task_type='team_member_leave' "
            "AND t.data->>'coordinator_run_id'=%s ORDER BY t.id", (int(task_id), str(round_id)),
        )
        rows = cur.fetchall()
    by_member = {}
    for row in rows:
        result = dict(row.get("result_summary") or {})
        by_member[int(row["member_id"])] = {
            "member_id": int(row["member_id"]), "task_id": int(row["task_id"]), "run_id": int(row["run_id"]),
            "status": execution._public_execution_status(row["status"]),
            "remote_left": result.get("remote_left") is True,
            "local_binding_released": result.get("local_binding_released") is True,
            "error_code": result.get("error_code") or result.get("cause_code") or row.get("error_code"),
        }
    items = list(by_member.values())
    if len(items) != int(data["unique_count"]):
        raise TeamError("team_execution_lost", "退出子任务结果不完整，请重跑核对。", retryable=True)
    success = sum(item["status"] == "success" for item in items)
    partial = sum(item["status"] == "partial_success" for item in items)
    failed = len(items) - success - partial
    status = "success" if success == len(items) else ("partial_success" if success or partial else "failed")
    summary = {"team_id": int(data["team_id"]), "requested_count": int(data["requested_count"]),
               "unique_count": len(items), "success_count": success, "partial_count": partial, "failed_count": failed,
               "item_pages": _pages(items)}
    if status != "success":
        summary.update(stage="member_leave", error_code=next(
            (item["error_code"] for item in items if item["status"] != "success" and item.get("error_code")),
            "team_member_leave_unconfirmed",
        ))
    message = f"成员退出处理完成，成功 {success} 位，部分完成 {partial} 位，失败 {failed} 位"
    observation = execution.diagnostics.member_observation(task_id, round_id, items, kind="team_member_leave", data=data)
    return gateway.OperationResult(status, summary, message, message if status != "success" else None,
                                   diagnostic=observation)


def _receipt_to_reuse(store, data, fixed, member):
    receipt = store.find_member_leave_receipt(
        int(data["team_id"]), int(fixed["member_id"]), account_id=int(fixed["account_id"]),
        remote_user_id=fixed["remote_user_id"], workspace_id=data["workspace_id"],
    )
    if not receipt:
        return None
    facts = dict(receipt.get("facts") or {})
    checked_at = datetime.fromisoformat(str(facts["checked_at"]).replace("Z", "+00:00"))
    verified_at = member.get("last_verified_at")
    if isinstance(verified_at, str):
        verified_at = datetime.fromisoformat(verified_at.replace("Z", "+00:00"))
    if member.get("membership_state") == "joined" and verified_at is not None and checked_at < verified_at:
        return None
    return facts


def _execute_member(context, data):
    execution = _execution()
    store = execution._store()
    fixed = data["member"]
    stage = "member_auth"
    remote_started = False
    remote_confirmed = False
    remote_returned = False
    request_id = f"team-member-leave:{context.run_id}"
    local_only = data.get("local_reconcile_only") is True
    with (nullcontext() if local_only else context.lease(resource_family=execution.RESOURCE_FAMILY, scope_kind="final")):
        try:
            context.checkpoint()
            team = _team(data)
            member = _member(team, store.get_member(team["id"], int(fixed["member_id"])), fixed=fixed)
            if not local_only and int(context.account_id) != int(fixed["account_id"]):
                raise TeamError("team_member_leave_target_changed", "退出执行账号与固定成员身份不符。", retryable=True)
            result = _receipt_to_reuse(store, data, fixed, member)
            if result is None:
                if local_only:
                    raise TeamError("team_member_leave_actor_unavailable", "退出账号不可用且缺少可复用的确认回执。",
                                    retryable=True)
                stage = "state_check"
                with store.transaction() as conn:
                    store._lock_account(conn, int(fixed["account_id"]))
                    current = _team(data, conn=conn, for_update=True)
                    _member(current, store.get_member(team["id"], int(fixed["member_id"]), conn=conn),
                            fixed=fixed, check_manager=True)
                stage = "member_auth"
                context.report(stage=stage, state="running", message="正在恢复成员账号认证")

                def on_authenticated():
                    nonlocal stage
                    report_phase(context.report, stage="member_auth", state="success", message="成员账号认证已恢复")
                    stage = "state_check"
                    context.report(stage=stage, state="running", message="正在核验成员身份与目标工作区")

                def before_leave():
                    nonlocal stage, remote_started
                    context.checkpoint()
                    report_phase(context.report, stage="state_check", state="success",
                                 message="成员身份与退出前工作区条件已核验")
                    stage = "member_leave"
                    context.report(stage=stage, state="running", message="正在使用成员账号退出指定工作区")
                    context.remote_request_started("team_member_leave", request_id=request_id, detail={
                        "team_id": team["id"], "workspace_id": data["workspace_id"],
                        "actor_account_id": fixed["account_id"], "member_id": fixed["member_id"],
                        "remote_user_id": fixed["remote_user_id"],
                    })
                    remote_started = True

                result = execution.remote_adapter().leave_workspace(
                    int(fixed["account_id"]), data["workspace_id"], fixed["remote_user_id"],
                    on_authenticated=on_authenticated, before_leave=before_leave,
                )
                remote_returned = True
                _validate_receipt(data, fixed, result)
                if not remote_started:
                    context.remote_request_started(
                        "team_member_leave_reconcile", intent_kind="read", request_id=request_id,
                        detail={"member_id": fixed["member_id"]},
                    )
                remote_confirmed = True
                _save_receipt(context, data, fixed, result)
                # 远端事实已确认，新增诊断不得中断后续本地写回。
                if remote_started:
                    report_phase(context.report, non_interrupting=True, stage="member_leave", state="success",
                                 message="远端成员退出已回读确认")
                else:
                    report_phase(context.report, non_interrupting=True, stage="state_check", state="success",
                                 message="完整远端名单已确认成员不在目标工作区")
                    report_phase(context.report, non_interrupting=True, stage="member_leave", state="skipped",
                                 message="成员已退出，无需发送退出请求")
            else:
                context.remote_request_started("team_member_leave_reconcile", intent_kind="read",
                                               request_id=request_id, detail={"member_id": fixed["member_id"]})
                remote_confirmed = True
                for phase in ("member_auth", "state_check", "member_leave"):
                    report_phase(context.report, non_interrupting=True, stage=phase, state="skipped",
                                 message="复用已确认的退出回执，本次仅修复本地归属，无需重新认证或执行远端退出")
            context.remote_request_receipt(outcome="local_commit_required", receipt_state="local_commit_required",
                                           request_id=request_id, detail={"remote_result_confirmed": True})
            stage = "persist"
            report_phase(context.report, non_interrupting=True, stage=stage, state="running",
                         message="正在保存退出结果并核对本地归属释放")
            with store.transaction() as conn:
                execution._validate_gateway_fence(context, conn)
                saved = store.apply_member_leave_receipt(
                    int(data["team_id"]), int(fixed["member_id"]), account_id=int(fixed["account_id"]),
                    remote_user_id=fixed["remote_user_id"], workspace_id=data["workspace_id"],
                    checked_at=result["checked_at"], task_id=context.task_id, run_id=context.run_id, conn=conn,
                )
            released = saved["local_binding_released"] is True
            reason = saved.get("reason_code")
            complete = released and not reason
            context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed", request_id=request_id,
                                           detail={"remote_result_confirmed": True,
                                                   "local_business_writeback_confirmed": True,
                                                   "local_readback_confirmed": True,
                                                   "local_binding_released": released})
            message = ("成员已退出并释放本地归属" if complete else
                       "成员已退出，原有加入请求仍可能继续执行" if reason == "team_member_leave_join_pending" else
                       "远端已退出，本地仍有需要保留的绑定占用")
            context.report(stage=stage, state="success" if complete else "failed", message=message,
                           detail={"reason_code": reason, "local_binding_released": released})
            summary = {"team_id": team["id"], "member_id": fixed["member_id"], "remote_left": True,
                       "local_binding_released": released}
            if reason:
                summary.update(error_code=reason, stage=stage)
            fact = execution.diagnostics.action("team_member_leave" if remote_started else "team_member_leave_reconcile",
                                                request_id, submitted=True, response="received",
                                                business="confirmed_success", local="saved")
            observation = execution.diagnostics.completed(stage, action_fact=fact)
            if not complete:
                observation["issues"] = [execution.diagnostics.problem(
                    reason or "team_member_leave_unconfirmed", component="team", stage=stage)]
            return gateway.OperationResult("success" if complete else "partial_success", summary, message,
                                           message if not complete else None, diagnostic=observation)
        except (gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            if not remote_confirmed:
                if isinstance(exc, CancellationRequested):
                    raise OperationCancelled(str(exc)) from exc
                if isinstance(exc, (OperationCancelled, OperationAccountDeactivated)):
                    raise
            rejected = str(getattr(exc, "code", "")) in {
                "team_member_leave_last_owner", "team_member_leave_rate_limited", "team_member_leave_rejected",
                "team_member_leave_deactivated_owner", "team_member_leave_active_workspace_required",
                "team_member_leave_manager", "team_member_leave_target_changed", "team_auth_required",
                "account_identity_changed", "team_permission_denied", "parameter_invalid",
            }
            if remote_started and not remote_confirmed:
                context.remote_request_receipt(
                    outcome="rejected" if rejected else "unknown",
                    receipt_state="rejected" if rejected else "unknown", request_id=request_id,
                    detail={"error_code": getattr(exc, "code", "team_member_leave_unconfirmed")},
                )
            fact = execution.diagnostics.failed_action("team_member_leave", request_id, exc,
                started=remote_started, returned=remote_returned, confirmed=remote_confirmed, rejected=rejected,
                local="save_failed" if stage == "persist" else None)
            return execution._failure(context, exc, stage, action_fact=fact, data={
                "member_id": fixed["member_id"], "remote_left": remote_confirmed, "local_binding_released": False,
            },
                                      remote_started=remote_confirmed or remote_started and not rejected)


def _validate_receipt(data, fixed, result):
    if (not isinstance(result, dict) or result.get("verified") is not True
            or str(result.get("workspace_id")) != str(data["workspace_id"])
            or str(result.get("remote_user_id")) != str(fixed["remote_user_id"])
            or int(result.get("account_id") or 0) != int(fixed["account_id"])):
        raise TeamError("team_member_leave_unconfirmed", "退出回执尚未确认指定成员与工作区。", retryable=True)
    try:
        checked_at = datetime.fromisoformat(str(result.get("checked_at")).replace("Z", "+00:00"))
        if checked_at.tzinfo is None:
            raise ValueError("缺少时区")
    except (TypeError, ValueError):
        raise TeamError("team_member_leave_receipt_missing", "退出回执缺少有效核验时间。", retryable=True) from None


def _save_receipt(context, data, fixed, result):
    execution = _execution()
    with execution._store().transaction() as conn:
        execution._validate_gateway_fence(context, conn)
        execution._store().save_execution_receipt(
            int(data["team_id"]), request_key=f"member-leave:{context.run_id}:{context.execution_id}",
            workspace_id=data["workspace_id"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), execution_fence=context.run_id,
            kind="member_leave", facts={**result, "actor_account_id": fixed["account_id"],
                                        "member_id": fixed["member_id"], "observed_at": result["checked_at"],
                                        "run_id": context.run_id, "execution_id": context.execution_id}, conn=conn,
        )


def retry_member_leaves(task, *, request_key):
    from core.teams import service
    from psycopg.rows import dict_row

    execution = _execution()
    task_id = int(task["id"])

    def action(conn):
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
            data={"leave_ordinal": 0, "leave_round_run_id": None, "leave_child_task_id": None, "leave_child_run_id": None},
            conn=conn,
        )
        return {"accepted": True, "reused": False, "task_id": task_id, "run_id": int(retried["id"]), "status": "queued"}

    return service._write(f"/api/operations/{task_id}/retry", {"task_id": str(task_id)}, request_key, 202, action)
