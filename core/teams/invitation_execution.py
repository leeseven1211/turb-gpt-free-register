"""Team 邀请发送、领取及确认回执。"""
from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import datetime, timezone

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.operations.phase_reporting import report_phase
from core.storage.teams import execution_tasks as task_storage
from core.teams import diagnostics
from core.teams.errors import TeamError
from core.teams import execution_common, join_execution, workspace_observation


def _receipt(context, team, invitation, kind, facts):
    data = execution_common._data(context)
    with execution_common._store().transaction() as conn:
        execution_common._validate_gateway_fence(context, conn)
        return execution_common._store().save_execution_receipt(
            team["id"], invitation_id=invitation["id"],
            request_key=f"{kind}:{context.run_id}:{context.execution_id}",
            workspace_id=team["workspace_id"], manager_account_id=int(data["manager_account_id"]),
            manager_revision=int(data["manager_revision"]), execution_fence=int(data["intent_fence"]),
            kind=kind, facts={**facts, "observed_at": facts.get("observed_at") or datetime.now(timezone.utc).isoformat(),
                             "run_id": context.run_id, "execution_id": context.execution_id}, conn=conn,
        )


def _invitation_for_child(context):
    data = execution_common._data(context)
    team = execution_common._team(data["team_id"])
    invitation = execution_common._required(execution_common._store().get_invitation(team["id"], int(data["invitation_id"])),
                           "invitation_not_found", "邀请不存在")
    if int(invitation["execution_fence"]) != int(data["intent_fence"]):
        raise TeamError("team_execution_lost", "加入执行围栏已变化", retryable=True)
    if str(data.get("workspace_id")) != str(team["workspace_id"]):
        raise TeamError("team_workspace_mismatch", "任务工作区与 Team 不符", retryable=True)
    return team, invitation


def _invite(context):
    data = execution_common._data(context)
    stage = "manager_verify"
    remote_started = False
    remote_completed = False
    accepted = False
    requested_at = None
    with context.lease(resource_family=execution_common.RESOURCE_FAMILY, scope_kind="final"):
        try:
            team, invitation = _invitation_for_child(context)
            if (context.account_id != int(team["manager_account_id"])
                    or int(data["manager_revision"]) != int(team["manager_revision"])):
                return execution_common._success({"manager_changed": True},
                                                        message="母号已更换，后续动作交给当前母号")
            join_execution._validate_target(context, team, invitation)
            context.report(stage=stage, state="running", message="正在核验母号与目标工作区")
            stage = "state_check"
            report_phase(context.report, stage=stage, state="running", message="正在回读成员和邀请事实")
            snapshot = workspace_observation._snapshot(context, team)
            report_phase(context.report, stage="manager_verify", state="success", message="管理身份已返回目标工作区快照")
            remote = snapshot["_snapshot_result"]
            invitation = execution_common._store().get_invitation(team["id"], invitation["id"])
            already_member = invitation["membership_state"] == "joined"
            if not invitation.get("invite_only"):
                states = execution_common._store().get_account_states(team["id"], [invitation["account_id"]])
                already_member = already_member or states[invitation["account_id"]].get("already_member")
            if already_member:
                report_phase(context.report, stage="state_check", state="success", message="已确认目标成员存在")
                report_phase(context.report, stage="invite", state="skipped", message="目标成员已存在，未发送邀请")
                report_phase(context.report, stage="persist", state="skipped", message="本次复用已保存成员事实，无新增邀请回执")
                return execution_common._success({"already_member": True}, message="成员已存在，继续核验保存")
            if invitation["invitation_state"] == "pending":
                report_phase(context.report, stage="state_check", state="success", message="已确认有效邀请存在")
                report_phase(context.report, stage="invite", state="skipped", message="有效邀请已存在，未重复发送")
                report_phase(context.report, stage="persist", state="skipped", message="本次复用已保存邀请事实，无新增邀请回执")
                return execution_common._success(
                    {"invitation_exists": True},
                    message="有效邀请已存在，等待对方接受" if invitation.get("invite_only") else "有效邀请已存在，继续接受",
                )
            if not (remote.get("members_complete") is True and remote.get("invitations_complete") is True):
                return join_execution._wait_intent(context, invitation, int(data["intent_fence"]), "waiting_sync", stage)
            report_phase(context.report, stage="state_check", state="success", message="成员和邀请完整快照已确认")
            stage = "invite"
            with execution_common._store().transaction() as conn:
                current = execution_common._store().get_team(team["id"], for_update=True, conn=conn)
                if (int(current["manager_revision"]) != int(data["manager_revision"])
                        or int(current["manager_account_id"]) != context.account_id):
                    return execution_common._success({"manager_changed": True}, message="母号已更换，重新进入步骤")
                reserved = execution_common._store().reserve_capacity(team["id"], invitation["id"], conn=conn)
            if not reserved["reserved"]:
                reason = reserved["reason_code"]
                if reason in {"waiting_sync", "waiting_capacity", "team_limit_required"}:
                    return join_execution._wait_intent(context, invitation, int(data["intent_fence"]),
                                        "waiting_capacity" if reason == "team_limit_required" else reason, stage)
                raise TeamError(reason, "Team 邀请前置条件未满足", retryable=True)
            context.checkpoint()
            context.report(stage=stage, state="running", message="正在发送指定工作区的普通成员邀请")
            context.remote_request_started(
                "team_invite", request_id=f"team-invite:{context.run_id}",
                detail={"team_id": team["id"], "workspace_id": team["workspace_id"],
                        "manager_account_id": context.account_id, "manager_revision": data["manager_revision"]},
            )
            requested_at = datetime.now(timezone.utc).isoformat()
            remote_started = True
            result = execution_common.remote_adapter().invite(context.account_id, team["workspace_id"], invitation["email_snapshot"])
            remote_completed = True
            returned_workspace = result.get("workspace_id")
            if returned_workspace and str(returned_workspace) != str(team["workspace_id"]):
                raise TeamError("team_workspace_mismatch", "邀请回执工作区不符", retryable=True)
            remote_invitation = result.get("invitation") or result
            remote_id = remote_invitation.get("remote_invitation_id") or remote_invitation.get("id")
            if not remote_id and remote_invitation.get("invitation_state") not in {"pending", "accepted"}:
                raise TeamError("team_invite_receipt_missing", "邀请回执尚未确认", retryable=True)
            facts = {"invitation_state": remote_invitation.get("invitation_state") or "pending",
                     "last_verified_at": datetime.now(timezone.utc).isoformat(),
                     "observed_at": requested_at}
            if remote_id:
                facts["remote_invitation_id"] = str(remote_id)
            accepted = True
            report_phase(context.report, non_interrupting=True, stage="persist", state="running", message="正在保存并读回邀请回执")
            _receipt(context, team, invitation, "invite", facts)
            persisted_invitation = execution_common._store().get_invitation(team["id"], invitation["id"])
            if persisted_invitation["invitation_state"] not in {"pending", "accepted"}:
                raise TeamError("team_save_failed", "邀请事实读回尚未确认", retryable=True)
            context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed",
                                           request_id=f"team-invite:{context.run_id}",
                                           detail={"remote_result_confirmed": True,
                                                   "local_business_writeback_confirmed": True,
                                                   "local_readback_confirmed": True})
            context.report(stage=stage, state="success", message="邀请事实已确认并保存")
            report_phase(context.report, non_interrupting=True, stage="persist", state="success", message="邀请回执已保存并读回确认")
            return execution_common._success({"team_id": team["id"], "invitation_id": invitation["id"]},
                                                    message="Team 邀请已保存", stage=stage, action_fact=diagnostics.action(
                        "team_invite", f"team-invite:{context.run_id}", submitted=True, response="received",
                        business="confirmed_success", local="saved"))
        except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            rejected = execution_common._known_remote_rejection(exc)
            if remote_started and not remote_completed:
                context.remote_request_receipt(outcome="rejected" if rejected else "unknown",
                                               receipt_state="rejected" if rejected else "unknown",
                                               request_id=f"team-invite:{context.run_id}",
                                               detail={"error_code": getattr(exc, "code", "team_invite_receipt_missing")})
            fact = diagnostics.failed_action("team_invite", f"team-invite:{context.run_id}", exc,
                started=remote_started, returned=remote_completed, confirmed=accepted, rejected=rejected,
                local="save_failed" if accepted else None)
            return execution_common._failure(context, exc, stage, action_fact=fact,
                            remote_started=remote_started and not remote_completed and not rejected)


def _accept(context):
    accepted = False
    accepted_saved = False
    from core.storage.runtime_config import encrypt_private_text

    data = execution_common._data(context)
    stage = "member_auth"
    remote_started = False
    remote_completed = False
    joined = False
    requested_at = None
    with context.lease(resource_family=execution_common.RESOURCE_FAMILY, scope_kind="final"):
        try:
            team, invitation = _invitation_for_child(context)
            if invitation.get("invite_only"):
                raise TeamError("team_external_accept_forbidden", "外部邀请由对方自行接受")
            join_execution._validate_target(context, team, invitation)
            context.report(stage=stage, state="running", message="正在核验成员账号与指定工作区")
            adapter = execution_common.remote_adapter()
            verification_started_at = datetime.now(timezone.utc).isoformat()
            verification = adapter.verify_member(context.account_id, team["workspace_id"])
            joined = _verified_joined(verification, team["workspace_id"])
            report_phase(context.report, stage="member_auth", state="success", message="成员账号认证已返回工作区核验结果")
            report_phase(context.report, stage="member_verify", state="running", message="正在核验指定工作区成员关系")
            if not joined:
                stage = "accept"
                if invitation["invitation_state"] != "pending":
                    raise TeamError("team_member_unconfirmed", "未发现可接受的目标工作区邀请", retryable=True)
                context.checkpoint()
                report_phase(context.report, stage=stage, state="running", message="正在接受已确认的工作区邀请")
                context.remote_request_started(
                    "team_accept", request_id=f"team-accept:{context.run_id}",
                    detail={"team_id": team["id"], "workspace_id": team["workspace_id"]},
                )
                requested_at = datetime.now(timezone.utc).isoformat()
                remote_started = True
                result = adapter.accept(context.account_id, team["workspace_id"], invitation)
                remote_completed = True
                returned_workspace = result.get("workspace_id")
                if returned_workspace and str(returned_workspace) != str(team["workspace_id"]):
                    raise TeamError("team_workspace_mismatch", "接受回执工作区不符", retryable=True)
                accepted = True
                _receipt(context, team, invitation, "accept", {
                    "invitation_state": "accepted", "last_verified_at": datetime.now(timezone.utc).isoformat(),
                    "observed_at": requested_at,
                })
                persisted_invitation = execution_common._store().get_invitation(team["id"], invitation["id"])
                if persisted_invitation["invitation_state"] != "accepted":
                    raise TeamError("team_save_failed", "接受事实读回尚未确认", retryable=True)
                context.remote_request_receipt(outcome="confirmed", receipt_state="confirmed",
                                               request_id=f"team-accept:{context.run_id}",
                                               detail={"remote_result_confirmed": True,
                                                       "local_business_writeback_confirmed": True,
                                                       "local_readback_confirmed": True})
                accepted_saved = True
                report_phase(context.report, non_interrupting=True, stage="accept", state="success", message="接受邀请回执已保存并读回确认")
                stage = "member_verify"
                context.checkpoint()
                verification_started_at = datetime.now(timezone.utc).isoformat()
                verification = adapter.verify_member(context.account_id, team["workspace_id"])
                joined = _verified_joined(verification, team["workspace_id"])
            else:
                report_phase(context.report, stage="accept", state="skipped", message="已确认成员关系，无需接受邀请")
            if not joined:
                raise TeamError("team_member_unconfirmed", "指定工作区成员关系尚未确认", retryable=True)
            stage = "member_verify"
            member = verification.get("member") or {}
            verified_at = datetime.now(timezone.utc).isoformat()
            facts = {"membership_state": "joined", "last_verified_at": verified_at,
                     "observed_at": verification_started_at,
                     "remote_user_id": member.get("remote_user_id") or member.get("id"),
                     "role": member.get("role") or "member"}
            # 远端加入事实先独立持久；随后加密或上下文保存失败仍保留 joined。
            _receipt(context, team, invitation, "member_verify", facts)
            report_phase(context.report, non_interrupting=True, stage="member_verify", state="success", message="目标工作区成员关系已确认并保存")
            stage = "persist"
            report_phase(context.report, non_interrupting=True, stage=stage, state="running", message="正在保存工作区认证上下文")
            auth_context = verification.get("auth_context")
            if not isinstance(auth_context, Mapping) or not auth_context:
                raise TeamError("team_save_failed", "工作区认证上下文尚未取得", retryable=True)
            auth_workspace = auth_context.get("workspace_id")
            auth_email = str(auth_context.get("email") or "").strip().casefold()
            if (str(auth_workspace) != str(team["workspace_id"])
                    or (auth_email and auth_email != str(invitation["email_snapshot"]).strip().casefold())
                    or (auth_context.get("account_id") is not None
                        and int(auth_context["account_id"]) != context.account_id)):
                raise TeamError("team_workspace_mismatch", "工作区认证身份不符", retryable=True)
            identity = str(auth_context.get("user_id") or auth_context.get("identity_ref")
                           or facts.get("remote_user_id") or context.account_id)
            encrypted = encrypt_private_text(json.dumps(dict(auth_context), ensure_ascii=False))
            context.checkpoint()
            with execution_common._store().transaction() as conn:
                execution_common._validate_gateway_fence(context, conn)
                execution_common._store().get_team(team["id"], for_update=True, conn=conn)
                current = task_storage.lock_join_invitation(conn, team["id"], invitation["id"])
                if int(current["execution_fence"]) != int(data["intent_fence"]):
                    raise TeamError("team_execution_lost", "结果保存执行围栏已变化", retryable=True)
                execution_common._store().put_auth_context(team["id"], context.account_id, workspace_id=team["workspace_id"],
                                          identity_ref=identity, encrypted_context=encrypted,
                                          verified_at=verified_at, conn=conn)
                execution_common._store().update_invitation(team["id"], invitation["id"], execution_fence=int(data["intent_fence"]),
                                           changes={"local_saved": True, "stage": "persist"}, conn=conn)
            context.report(stage=stage, state="success", message="成员关系与工作区认证上下文已保存")
            return execution_common._success(
                {"team_id": team["id"], "invitation_id": invitation["id"], "membership_state": "joined",
                 "local_saved": True}, message="Team 成员已核验并保存", stage=stage,
                action_fact=diagnostics.action("team_accept", f"team-accept:{context.run_id}", submitted=remote_started,
                    response="received" if remote_started else None,
                    business="confirmed_success" if remote_started else None, local="saved" if remote_started else "not_attempted"),
            )
        except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            rejected = execution_common._known_remote_rejection(exc)
            if remote_started and not remote_completed:
                context.remote_request_receipt(outcome="rejected" if rejected else "unknown",
                                               receipt_state="rejected" if rejected else "unknown",
                                               request_id=f"team-accept:{context.run_id}",
                                               detail={"error_code": getattr(exc, "code", "team_accept_receipt_missing")})
            fact = diagnostics.failed_action("team_accept", f"team-accept:{context.run_id}", exc,
                started=remote_started, returned=remote_completed, confirmed=accepted, rejected=rejected,
                local="saved" if accepted_saved else "save_failed" if accepted else None)
            return execution_common._failure(context, exc, stage, action_fact=fact,
                            remote_started=remote_started and not remote_completed and not rejected,
                            joined=joined)


def _verified_joined(verification, workspace_id):
    returned_workspace = verification.get("workspace_id")
    if returned_workspace is not None and str(returned_workspace) != str(workspace_id):
        raise TeamError("team_workspace_mismatch", "成员核验工作区不符", retryable=True)
    return verification.get("joined") is True and returned_workspace is not None
