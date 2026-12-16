"""Team 加入意图的成员步骤以及执行身份的调度。"""
from __future__ import annotations

from core.storage.teams.work_unit import unit
from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.teams import diagnostics
from core.teams.errors import TeamError
from core.teams import execution_common, submission, workspace_observation


def _identity_coordinator(context):
    """HTTP 固定父任务先持久受理，母号暂忙时等空闲再建认证子任务。"""
    data = execution_common._data(context)
    attempted_team = None
    try:
        context.checkpoint()
        child_run_id = data.get("identity_run_id")
        child = execution_common._operations().get_run(int(child_run_id)) if child_run_id else None
        if child and child["status"] not in execution_common._ACTIVE and data.get("team_id"):
            current = execution_common._team(data["team_id"])
            child_data = child.get("data") or {}
            if (int(child.get("account_id") or 0) != int(current["manager_account_id"])
                    or int(child_data.get("manager_revision") or 0) != int(current["manager_revision"])):
                child = None
        if child and execution_common._restart_recoverable(child):
            retried = execution_common._retry_child_after_interrupt(child)
            if retried is None:
                return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason="waiting_account", stage="manager_verify")
            return context.defer(delay_seconds=0, reason="waiting_child", stage="manager_verify",
                                 data={"identity_task_id": int(child["task_id"]),
                                       "identity_run_id": int(retried["id"])})
        manager_changed = bool(child and (child.get("result_summary") or {}).get("manager_changed"))
        if child is None or manager_changed:
            payload = {
                **data, "identity_child": True, "parent_task_id": context.task_id,
                "coordinator_task_id": context.task_id, "coordinator_run_id": context.run_id,
                "source_id": f"team:identity:{context.run_id}",
                "request_key": f"team:identity:{context.run_id}",
            }
            if data.get("team_id"):
                current = execution_common._team(data["team_id"])
                attempted_team = current
                payload.update(manager_account_id=current["manager_account_id"],
                               manager_revision=current["manager_revision"])
                payload["source_id"] += f":manager:{current['manager_revision']}"
                payload["request_key"] += f":manager:{current['manager_revision']}"
            try:
                submitted = submission.enqueue_operation(None, context.task_type, payload)
            except TeamError as exc:
                if exc.code != "team_account_busy":
                    raise
                return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason="waiting_account", stage="manager_verify")
            return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason="waiting_child", stage="manager_verify",
                                 data={"identity_task_id": submitted["task_id"],
                                       "identity_run_id": submitted["run_id"]})
        if child["status"] in execution_common._ACTIVE:
            return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason="waiting_child", stage="manager_verify")
        summary = child.get("result_summary") or {}
        status = str(child["status"])
        if status == "deactivated" and context.task_type == "team_sync":
            current = execution_common._team(data["team_id"])
            child_data = child.get("data") or {}
            if (int(child.get("account_id") or 0) != int(current["manager_account_id"])
                    or int(child_data.get("manager_revision") or 0) != int(current["manager_revision"])):
                return context.defer(
                    delay_seconds=0, reason="waiting_child", stage="manager_verify",
                    data={"identity_task_id": None, "identity_run_id": None},
                )
            error = TeamError("account_deactivated", "管理账号已停用", retryable=True)
            execution_common._store().update_team_runtime(
                current["id"], changes={"last_sync_status": "failed"},
                manager_revision=current["manager_revision"],
            )
            workspace_observation._save_sync_observation(context, current, status="failed", error=error, stage="manager_verify")
            outcome = execution_common._failure(context, error, "manager_verify")
            observed = diagnostics.parent_child(context, child, "identity")
            observed["primary"] = outcome.as_dict()["diagnostic"]["primary"]
            return gateway.OperationResult(outcome.status, outcome.summary, outcome.message, outcome.error,
                                           diagnostic=observed)
        if status == "attention_required":
            return gateway.OperationResult.request_unknown("Team 子任务回执尚待核验", summary,
                                                         diagnostic=diagnostics.parent_child(context, child, "identity"))
        if status not in {"success", "partial_success", "failed", "cancelled", "interrupted", "deactivated"}:
            status = "failed"
        return gateway.OperationResult(status, summary,
                                       "Team 后台执行完成" if status == "success" else "Team 后台执行尚未完成",
                                       child.get("error_message"), diagnostic=diagnostics.parent_child(context, child, "identity"))
    except OperationCancelled:
        raise
    except gateway.SETTLEMENT_CONTROL_ERRORS:
        raise
    except Exception as exc:
        if context.task_type == "team_sync" and data.get("team_id"):
            current = execution_common._team(data["team_id"])
            if attempted_team is not None:
                if (current["manager_account_id"] != attempted_team["manager_account_id"]
                        or current["manager_revision"] != attempted_team["manager_revision"]):
                    return context.defer(
                        delay_seconds=0, reason="waiting_child", stage="manager_verify",
                        data={"identity_task_id": None, "identity_run_id": None},
                    )
                current = attempted_team
            execution_common._store().update_team_runtime(
                current["id"], changes={"last_sync_status": "failed"},
                manager_revision=current["manager_revision"],
            )
            workspace_observation._save_sync_observation(context, current, status="failed", error=exc, stage="manager_verify")
        return execution_common._failure(context, exc, "manager_verify")


def _join(context):
    data = execution_common._data(context)
    store = execution_common._store()
    team_id, invitation_id = int(data["team_id"]), int(data["invitation_id"])
    fence = data.get("intent_fence")
    stage = "state_check"
    try:
        context.checkpoint()
        invitation = execution_common._required(store.get_invitation(team_id, invitation_id),
                               "invitation_not_found", "邀请不存在")
        if fence is None:
            with store.write_scope() as conn:
                execution_common._validate_gateway_fence(context, conn)
                invitation = unit(conn).start_invitation_execution(
                    team_id, invitation_id, task_id=context.task_id, run_id=context.run_id,
                )
            # 先提交协调围栏，重启后再创建子任务，避免子任务持旧围栏继续写入。
            return context.defer(delay_seconds=0, reason="waiting_child", stage=stage,
                                 data={"intent_fence": invitation["execution_fence"]})
        if (int(invitation["execution_fence"]) != int(fence)
                or int(invitation.get("last_run_id") or 0) != context.run_id):
            raise TeamError("team_execution_lost", "加入执行围栏已变化", retryable=True)
        team = execution_common._team(team_id)
        invite_only = bool(invitation.get("invite_only"))
        for phase in (("invite",) if invite_only else ("invite", "accept")):
            stage = phase
            if phase == "invite" and invitation["membership_state"] == "joined":
                continue
            if phase == "invite" and (invitation["invitation_state"] == "pending" or
                                       (not invite_only and invitation["invitation_state"] == "accepted")):
                continue
            child_id = data.get(f"{phase}_run_id")
            child = execution_common._operations().get_run(int(child_id)) if child_id else None
            if child and execution_common._restart_recoverable(child):
                retried = execution_common._retry_child_after_interrupt(child)
                if retried is None:
                    return _wait_intent(context, invitation, int(fence), "waiting_account", phase)
                return _wait_intent(
                    context, invitation, int(fence), "waiting_child", phase,
                    data={f"{phase}_task_id": int(child["task_id"]), f"{phase}_run_id": int(retried["id"])},
                )
            # 母号切换只发生在步骤边界；已经发出的请求继续保留原身份回执。
            manager_changed = phase == "invite" and child and (
                (child.get("result_summary") or {}).get("manager_changed") is True
            )
            if child is None or manager_changed:
                try:
                    submitted = _spawn_join_child(context, phase, team, invitation, int(fence))
                except TeamError as exc:
                    if exc.code != "team_account_busy":
                        raise
                    return _wait_intent(context, invitation, int(fence), "waiting_account", stage)
                return _wait_intent(
                    context, invitation, int(fence), "waiting_child", stage,
                    data={f"{phase}_task_id": submitted["task_id"],
                          f"{phase}_run_id": submitted["run_id"]},
                )
            if child["status"] in execution_common._ACTIVE:
                return _wait_intent(context, invitation, int(fence), "waiting_child", stage)
            if child["status"] != "success":
                summary = child.get("result_summary") or {}
                code = child.get("error_code") or summary.get("error_code") or "team_child_failed"
                store.update_invitation(team_id, invitation_id, execution_fence=int(fence), changes={
                    "execution_status": "failed", "active": False, "stage": summary.get("stage") or phase,
                    "waiting_reason_code": None, "reason_code": code,
                    "error_message": str((summary.get("error_info") or {}).get("message") or "Team 子任务未完成"),
                })
                values = {"team_id": team_id, "invitation_id": invitation_id,
                          "error_code": code, "stage": summary.get("stage") or phase,
                          "child_task_id": child["task_id"], "child_run_id": child["id"]}
                values.update(diagnostics.child_failure_context(context, child, phase))
                return gateway.OperationResult.failed("Team 子任务未完成，可继续或重跑", values,
                                                      diagnostic=diagnostics.parent_child(context, child, phase))
        invitation = store.get_invitation(team_id, invitation_id)
        if invite_only:
            if not ((invitation["membership_state"] == "joined" and invitation["local_saved"])
                    or invitation["invitation_state"] == "pending"):
                raise TeamError("team_save_failed", "外部邀请事实尚未完整保存", retryable=True)
        elif invitation["membership_state"] != "joined" or not invitation["local_saved"]:
            raise TeamError("team_save_failed", "成员核验与保存尚未完整", retryable=True)
        store.update_invitation(team_id, invitation_id, execution_fence=int(fence), changes={
            "execution_status": "success", "stage": "complete", "active": False,
            "waiting_reason_code": None, "reason_code": None, "error_message": None,
        })
        message = "指定 Team 成员关系已核验并保存"
        if invite_only:
            message = ("外部成员加入事实已核验并保存" if invitation["membership_state"] == "joined"
                       else "外部邀请已保存，等待对方接受")
        return execution_common._success(
            {"team_id": team_id, "invitation_id": invitation_id,
             "membership_state": invitation["membership_state"],
             "invitation_state": invitation["invitation_state"],
             "local_saved": invitation["local_saved"], "invite_only": invite_only},
            message=message,
        )
    except OperationCancelled:
        if fence is not None:
            store.update_invitation(team_id, invitation_id, execution_fence=int(fence), changes={
                "execution_status": "cancelled", "active": False, "waiting_reason_code": None,
            })
        raise
    except gateway.SETTLEMENT_CONTROL_ERRORS:
        raise
    except Exception as exc:
        info = execution_common._error_info(exc, stage)
        if fence is not None:
            store.update_invitation(team_id, invitation_id, execution_fence=int(fence), changes={
                "execution_status": "failed", "active": False, "stage": stage,
                "reason_code": info["code"], "error_message": info["message"],
                "waiting_reason_code": None,
            })
        return execution_common._failure(context, exc, stage)


def _wait_intent(context, invitation, fence, reason, stage, *, data=None):
    execution_common._store().update_invitation(invitation["team_id"], invitation["id"], execution_fence=fence, changes={
        "execution_status": "waiting", "stage": stage, "waiting_reason_code": reason,
    })
    return context.defer(delay_seconds=execution_common._WAIT_SECONDS, reason=reason, stage=stage, data=data)


def _spawn_join_child(context, phase, team, invitation, fence):
    payload = {
        "team_id": team["id"], "workspace_id": team["workspace_id"],
        "invitation_id": invitation["id"],
        "account_id": None if invitation.get("invite_only") else invitation["account_id"],
        "invite_only": bool(invitation.get("invite_only")),
        "email_snapshot": invitation["email_snapshot"], "parent_task_id": context.task_id,
        "parent_run_id": context.run_id, "intent_fence": fence,
        "manager_account_id": team["manager_account_id"], "manager_revision": team["manager_revision"],
        "request_key": f"team-join:{context.run_id}:{phase}:manager:{team['manager_revision']}",
    }
    return submission.enqueue_operation(None, f"team_{phase}", payload)


def _validate_target(context, team, invitation):
    from core.teams.domain import classify
    if not invitation.get("invite_only"):
        state = execution_common._store().get_account_states(team["id"], [invitation["account_id"]]).get(invitation["account_id"])
        category, reason = classify(state, invitation["email_snapshot"])
        if category in {"unavailable", "another_team", "missing_auth"}:
            raise TeamError(reason, "Team 目标账号当前不能执行", retryable=True)
    check = execution_common._store().reserve_capacity(team["id"], invitation["id"], for_invite=False)
    if not check["reserved"]:
        raise TeamError(check["reason_code"], "账号 Team 业务归属已变化", retryable=True)
    context.checkpoint()
