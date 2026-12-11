"""执行单个成员的远端退出并保存已确认的回执。"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime

from core.auth.state_machine import CancellationRequested
from core.operations import task_gateway as gateway
from core.operations.phase_reporting import report_phase
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.teams import execution_common as execution
from core.teams.errors import TeamError


def _team(data, *, conn=None, for_update=False):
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
