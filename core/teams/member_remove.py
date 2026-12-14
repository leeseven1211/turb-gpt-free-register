"""使用管理母号移出单个成员，并持久确认远端及本地结果。"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import datetime

from core.storage.teams.work_unit import unit
from core.auth.state_machine import CancellationRequested
from core.operations import task_gateway as gateway
from core.operations.phase_reporting import report_phase
from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
from core.teams import execution_common as execution
from core.teams.errors import TeamError
from core.teams.member_remove_remote import remove_member


def _team(data, *, conn=None, for_update=False, fixed_manager=False):
    team = unit(conn).get_team(int(data["team_id"]), for_update=for_update)
    execution._required(team, "team_not_found", "Team 不存在")
    if str(team["workspace_id"]) != str(data["workspace_id"]):
        raise TeamError("team_workspace_mismatch", "移出任务的工作区身份已变化。", retryable=True)
    if fixed_manager and (int(team["manager_account_id"]) != int(data["manager_account_id"])
                          or int(team["manager_revision"]) != int(data["manager_revision"])):
        raise TeamError("team_member_remove_manager_changed", "管理母号已更换，请按当前母号重新提交。", retryable=True)
    return team


def _member(team, member, *, fixed=None, submitting=False):
    if member is None:
        raise TeamError("team_member_remove_member_missing", "目标成员记录不存在。", retryable=True)
    states = {"joined"} if submitting else {"joined", "left"}
    if not member.get("remote_user_id") or member.get("membership_state") not in states:
        raise TeamError("team_member_remove_ineligible", "成员缺少已确认的远端工作区身份。", retryable=True)
    if fixed and (member.get("account_id") != fixed.get("account_id")
                  or str(member["remote_user_id"]) != str(fixed["remote_user_id"])
                  or str(member.get("email") or "").strip().casefold() != fixed.get("email", "")):
        raise TeamError("team_member_remove_target_changed", "成员关联、邮箱或远端身份已变化，请重新选择。", retryable=True)
    manager_email = str(team.get("manager_email") or "").strip().casefold()
    if (member.get("account_id") == int(team["manager_account_id"])
            or manager_email and str(member.get("email") or "").strip().casefold() == manager_email):
        raise TeamError("team_member_remove_manager", "请先更换管理母号，再移出原管理母号。", retryable=True)
    return member


def _receipt_to_reuse(store, data, fixed, member):
    receipt = store.find_member_remove_receipt(
        int(data["team_id"]), int(fixed["member_id"]), account_id=fixed.get("account_id"),
        remote_user_id=fixed["remote_user_id"], workspace_id=data["workspace_id"],
    )
    if not receipt:
        return None
    facts = dict(receipt.get("facts") or {})
    checked = datetime.fromisoformat(str(facts["checked_at"]).replace("Z", "+00:00"))
    verified = member.get("last_verified_at")
    if isinstance(verified, str):
        verified = datetime.fromisoformat(verified.replace("Z", "+00:00"))
    if member.get("membership_state") == "joined" and verified is not None and checked < verified:
        return None
    return facts


def _validate_receipt(data, fixed, result):
    if (not isinstance(result, dict) or result.get("verified") is not True
            or str(result.get("workspace_id")) != str(data["workspace_id"])
            or str(result.get("remote_user_id")) != str(fixed["remote_user_id"])
            or int(result.get("manager_account_id") or 0) != int(data["manager_account_id"])):
        raise TeamError("team_member_remove_unconfirmed", "移出回执尚未确认指定母号、成员与工作区。", retryable=True)
    try:
        checked = datetime.fromisoformat(str(result.get("checked_at")).replace("Z", "+00:00"))
        if checked.tzinfo is None:
            raise ValueError("缺少时区")
    except (TypeError, ValueError):
        raise TeamError("team_member_remove_receipt_missing", "移出回执缺少有效核验时间。", retryable=True) from None


def _save_receipt(context, data, fixed, result):
    with execution._store().write_scope() as conn:
        execution._validate_gateway_fence(context, conn)
        unit(conn).save_execution_receipt(
            int(data["team_id"]), request_key=f"member-remove:{context.run_id}:{context.execution_id}",
            workspace_id=data["workspace_id"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), execution_fence=context.run_id,
            kind="member_remove", facts={**result, "account_id": fixed.get("account_id"),
                "member_id": fixed["member_id"], "observed_at": result["checked_at"],
                "run_id": context.run_id, "execution_id": context.execution_id},
        )


def _execute_member(context, data):
    store, fixed = execution._store(), data["member"]
    stage = "manager_verify"
    started = returned = confirmed = False
    request_id = f"team-member-remove:{context.run_id}"
    local_only = data.get("local_reconcile_only") is True
    lease = nullcontext() if local_only else context.lease(resource_family=execution.RESOURCE_FAMILY, scope_kind="final")
    with lease:
        try:
            context.checkpoint()
            team = _team(data)
            member = _member(team, store.get_member(team["id"], int(fixed["member_id"])), fixed=fixed)
            result = _receipt_to_reuse(store, data, fixed, member)
            if result is None:
                if local_only:
                    raise TeamError("team_member_remove_manager_unavailable", "管理母号不可用且缺少已确认的移出回执。")
                _team(data, fixed_manager=True)
                if int(context.account_id or 0) != int(data["manager_account_id"]):
                    raise TeamError("team_member_remove_manager_changed", "移出执行账号与管理母号不符。")
                context.report(stage=stage, state="running", message="正在恢复管理母号认证")

                def on_authenticated():
                    nonlocal stage
                    report_phase(context.report, stage="manager_verify", state="success", message="管理母号认证已恢复")
                    stage = "state_check"
                    context.report(stage=stage, state="running", message="正在核验母号权限和指定成员身份")

                def before_remove():
                    nonlocal stage, started
                    context.checkpoint()
                    current = _team(data, fixed_manager=True)
                    _member(current, store.get_member(team["id"], int(fixed["member_id"])), fixed=fixed)
                    report_phase(context.report, stage="state_check", state="success", message="母号权限及移出条件已核验")
                    stage = "member_remove"
                    context.report(stage=stage, state="running", message="正在使用管理母号移出指定成员")
                    context.remote_request_started("team_member_remove", request_id=request_id, detail={
                        "team_id": team["id"], "workspace_id": data["workspace_id"],
                        "manager_account_id": data["manager_account_id"], "member_id": fixed["member_id"],
                        "remote_user_id": fixed["remote_user_id"],
                    })
                    started = True

                result = remove_member(execution.remote_adapter(), int(data["manager_account_id"]),
                    data["workspace_id"], fixed["remote_user_id"], email=fixed.get("email") or None,
                    on_authenticated=on_authenticated, before_remove=before_remove)
                returned = True
                _validate_receipt(data, fixed, result)
                confirmed = True
                if not started:
                    context.remote_request_started("team_member_remove_reconcile", intent_kind="read",
                        request_id=request_id, detail={"member_id": fixed["member_id"]})
                _save_receipt(context, data, fixed, result)
                report_phase(context.report, non_interrupting=True, stage="state_check", state="success",
                             message="完整远端名单已核验指定成员身份")
                report_phase(context.report, non_interrupting=True, stage="member_remove", state="success" if started else "skipped",
                             message="指定成员已从远端工作区移出" if started else "成员已不在远端工作区，无需再次移出")
            else:
                context.remote_request_started("team_member_remove_reconcile", intent_kind="read",
                    request_id=request_id, detail={"member_id": fixed["member_id"]})
                confirmed = True
                for phase in ("manager_verify", "state_check", "member_remove"):
                    report_phase(context.report, non_interrupting=True, stage=phase, state="skipped",
                                 message="复用已确认的移出回执，本次仅修复本地归属")
            context.remote_request_receipt(outcome="local_commit_required", receipt_state="local_commit_required",
                request_id=request_id, detail={"remote_result_confirmed": True})
            stage = "persist"
            report_phase(context.report, non_interrupting=True, stage=stage, state="running", message="正在保存移出结果并核对本地归属")
            with store.write_scope() as conn:
                execution._validate_gateway_fence(context, conn)
                saved = unit(conn).apply_member_remove_receipt(int(data["team_id"]), int(fixed["member_id"]),
                    account_id=fixed.get("account_id"), remote_user_id=fixed["remote_user_id"],
                    workspace_id=data["workspace_id"], checked_at=result["checked_at"],
                    task_id=context.task_id, run_id=context.run_id)
            if saved["member"]["membership_state"] != "left" or saved.get("superseded"):
                raise TeamError("team_member_remove_newer_evidence", "存在更新的成员关系证据，请重新核验当前名单。")
            released, reason = saved["local_binding_released"] is True, saved.get("reason_code")
            context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed", request_id=request_id,
                detail={"remote_result_confirmed": True, "local_business_writeback_confirmed": True,
                        "local_readback_confirmed": True, "local_binding_released": released})
            complete = released and not reason
            message = "成员已移出并释放本地归属" if complete else "成员已移出，本地仍有未结束的加入请求或绑定占用"
            context.report(stage=stage, state="success" if complete else "failed", message=message,
                           detail={"reason_code": reason, "local_binding_released": released})
            summary = {"team_id": team["id"], "member_id": fixed["member_id"],
                       "remote_removed": True, "local_binding_released": released}
            if reason:
                summary.update(error_code=reason, stage=stage)
            fact = execution.diagnostics.action("team_member_remove" if started else "team_member_remove_reconcile",
                request_id, submitted=started, response="received" if started else None,
                business="confirmed_success", local="saved")
            return gateway.OperationResult("success" if complete else "partial_success", summary, message,
                message if not complete else None, diagnostic=execution.diagnostics.completed(stage, action_fact=fact))
        except (gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            if not confirmed:
                if isinstance(exc, CancellationRequested):
                    raise OperationCancelled(str(exc)) from exc
                if isinstance(exc, (OperationCancelled, OperationAccountDeactivated)):
                    raise
            code = str(getattr(exc, "code", ""))
            rejected = code in {"team_member_remove_last_owner", "team_member_remove_rate_limited",
                "team_member_remove_rejected", "team_member_remove_manager", "team_member_remove_target_changed",
                "team_member_remove_permission_denied", "team_member_remove_members_incomplete", "team_auth_required",
                "account_identity_changed", "team_permission_denied", "team_workspace_deactivated", "parameter_invalid"}
            if started and not confirmed:
                context.remote_request_receipt(outcome="rejected" if rejected else "unknown",
                    receipt_state="rejected" if rejected else "unknown", request_id=request_id,
                    detail={"error_code": code or "team_member_remove_unconfirmed"})
            fact = execution.diagnostics.failed_action("team_member_remove", request_id, exc,
                started=started, returned=returned, confirmed=confirmed, rejected=rejected,
                local="save_failed" if stage == "persist" else None)
            return execution._failure(context, exc, stage, action_fact=fact,
                data={"member_id": fixed["member_id"], "remote_removed": confirmed, "local_binding_released": False},
                remote_started=confirmed or started and not rejected)
