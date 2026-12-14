"""执行单个成员的远端角色调整并保存已确认的回执。"""
from __future__ import annotations

from datetime import datetime

from core.storage.teams.work_unit import unit
from core.operations import task_gateway as gateway
from core.operations.phase_reporting import report_phase
from core.operations.runtime import OperationCancelled
from core.teams import execution_common as execution
from core.teams.errors import TeamError


def _fixed_team(data, *, conn=None, for_update=False):
    team = unit(conn).get_team(int(data["team_id"]), for_update=for_update)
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


def _execute_member(context):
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
    store = execution._store()
    with store.write_scope() as conn:
        execution._validate_gateway_fence(context, conn)
        unit(conn).save_execution_receipt(
            int(data["team_id"]), request_key=f"member-role:{context.run_id}:{context.execution_id}",
            workspace_id=data["workspace_id"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), execution_fence=context.run_id,
            kind="member_role", facts={**result, "member_id": fixed["member_id"],
                                       "observed_at": result["checked_at"],
                                       "run_id": context.run_id, "execution_id": context.execution_id},
        )
    with store.write_scope() as conn:
        execution._validate_gateway_fence(context, conn)
        team = _fixed_team(data, conn=conn, for_update=True)
        _eligible_member(team, unit(conn).get_member(int(data["team_id"]), int(fixed["member_id"]),
                                                for_update=True),
                         role=data["role"], fixed_remote_id=fixed["remote_user_id"])
        saved = unit(conn).apply_member_role_receipt(
            int(data["team_id"]), int(fixed["member_id"]), remote_user_id=fixed["remote_user_id"],
            role=data["role"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), workspace_id=data["workspace_id"],
            checked_at=result["checked_at"], task_id=context.task_id, run_id=context.run_id,
        )
        if saved.get("role") != data["role"] or saved.get("remote_user_id") != fixed["remote_user_id"]:
            raise TeamError("team_save_failed", "角色事实本地读回尚未确认，可重跑继续核验。", retryable=True)
