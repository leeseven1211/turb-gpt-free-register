"""管理账号探测、工作区同步及权限复核任务。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.operations import task_gateway as gateway
from core.operations.runtime import OperationCancelled
from core.operations.phase_reporting import report_phase
from core.teams import diagnostics
from core.teams.errors import TeamError
from core.teams import execution_common, join_execution, workspace_observation


def _probe(context):
    if context.account_id is None:
        return join_execution._identity_coordinator(context)
    data = execution_common._data(context)
    store = execution_common._store()
    probe_id = int(data["probe_id"])
    public_task_id = int(data.get("coordinator_task_id") or context.task_id)
    public_run_id = int(data.get("coordinator_run_id") or context.run_id)
    stage = "manager_auth"
    with context.lease(resource_family=execution_common.RESOURCE_FAMILY, scope_kind="final"):
        try:
            context.checkpoint()
            store.update_probe(probe_id, status="running", stage=stage,
                               task_id=public_task_id, run_id=public_run_id)
            context.report(stage=stage, state="running", message="正在核验管理账号认证材料")
            stage = "workspace_discovery"
            context.report(stage=stage, state="running", message="正在读取账号可访问的工作区")
            report_phase(context.report, stage="permission_check", state="running", message="随工作区发现收集管理权限证据")
            result = execution_common.remote_adapter().discover(context.account_id, data.get("target_workspace_id"))
            workspaces = list(result.get("workspaces") or [])
            context.checkpoint()
            report_phase(context.report, stage="manager_auth", state="success", message="管理账号认证已返回工作区查询结果")
            report_phase(context.report, stage="workspace_discovery", state="success", message="账号可访问工作区已读取")
            stage = "permission_check"
            store.update_probe(probe_id, status="success", stage="complete", workspaces=workspaces,
                               task_id=public_task_id, run_id=public_run_id)
            candidates = [row for row in workspaces if row.get("role") in {"owner", "admin"}]
            if not candidates:
                report_phase(context.report, stage=stage, state="skipped", message="未发现需探测管理权限的工作区")
            elif any((row.get("permission_evidence") or {}).get("reason_code") for row in candidates):
                report_phase(context.report, stage=stage, state="failed", message="部分工作区管理权限探测未完成，已保存实际证据")
            elif all(row.get("can_manage") is True for row in candidates):
                report_phase(context.report, stage=stage, state="success", message="工作区管理权限已确认并保存")
            else:
                report_phase(context.report, stage=stage, message="工作区证据已保存，管理权限结果尚未明确")
            return execution_common._success({"probe_id": probe_id,
                                                     "workspace_count": len(workspaces)},
                                                    message="Team 绑定探测完成")
        except OperationCancelled:
            store.update_probe(probe_id, status="cancelled", stage=stage)
            raise
        except (gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            store.update_probe(probe_id, status="failed", stage=stage, error_info=execution_common._error_info(exc, stage))
            return execution_common._failure(context, exc, stage)


def _sync(context):
    if context.account_id is None:
        return join_execution._identity_coordinator(context)
    data = execution_common._data(context)
    team = execution_common._team(data["team_id"])
    stage = "manager_verify"
    with context.lease(resource_family=execution_common.RESOURCE_FAMILY, scope_kind="final"):
        try:
            # 已发请求固定使用原管理身份；新任务从当前配置取得身份。
            if (context.account_id != int(team["manager_account_id"])
                    or int(data.get("manager_revision") or 0) != int(team["manager_revision"])):
                return execution_common._success({"manager_changed": True}, message="母号已更换，交给当前身份")
            execution_common._store().update_team_runtime(team["id"], changes={"last_sync_status": "running"},
                                         manager_revision=team["manager_revision"])
            context.report(stage=stage, state="running", message="正在核验管理母号与目标工作区")
            stage = "state_check"
            report_phase(context.report, stage=stage, state="running", message="正在读取目标工作区成员与邀请")
            saved = workspace_observation._snapshot(context, team)
            report_phase(context.report, stage="manager_verify", state="success", message="原管理身份已返回目标工作区快照")
            if (int(saved["manager_account_id"]) != context.account_id
                    or int(saved["manager_revision"]) != int(team["manager_revision"])):
                return execution_common._success({"manager_changed": True}, message="旧母号回执已保存，继续核验当前身份")
            complete = saved.get("members_complete") is True and saved.get("invitations_complete") is True
            report_phase(context.report, stage="state_check", state="success" if complete else "failed",
                         message="成员和邀请证据完整" if complete else "成员或邀请证据不完整，保留已返回事实")
            report_phase(context.report, stage="persist", state="running", message="正在保存 Team 同步与可用性观察")
            workspace_observation._save_sync_observation(
                context, team, status="success" if complete else "partial_success",
                snapshot=saved.get("_snapshot_result"),
            )
            context.report(stage="persist", state="success", message="Team 成员、邀请及订阅证据已保存")
            return gateway.OperationResult("success" if complete else "partial_success",
                                           {"team_id": team["id"], "snapshot_complete": complete},
                                           "Team 同步完成" if complete else "Team 部分证据已同步",
                                           diagnostic=diagnostics.completed("persist") if complete else {
                                               "issues": [diagnostics.problem("team_snapshot_incomplete",
                                                                              component="team", stage="state_check")],
                                               "last_observed_stage": "persist"})
        except OperationCancelled:
            execution_common._store().update_team_runtime(team["id"], changes={"last_sync_status": "interrupted"},
                                         manager_revision=team["manager_revision"])
            raise
        except (gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            execution_common._store().update_team_runtime(team["id"], changes={"last_sync_status": "failed"},
                                         manager_revision=team["manager_revision"])
            workspace_observation._save_sync_observation(context, team, status="failed", error=exc, stage=stage)
            return execution_common._failure(context, exc, stage)


def _reverify(context):
    if context.account_id is None:
        return join_execution._identity_coordinator(context)
    data = execution_common._data(context)
    team = execution_common._team(data["team_id"])
    with context.lease(resource_family=execution_common.RESOURCE_FAMILY, scope_kind="final"):
        try:
            if (context.account_id != int(team["manager_account_id"])
                    or int(data.get("manager_revision") or 0) != int(team["manager_revision"])):
                return execution_common._success({"manager_changed": True}, message="母号已更换，交给当前身份")
            context.report(stage="manager_verify", state="running", message="正在重新核验工作区管理权限")
            result = execution_common.remote_adapter().discover(context.account_id, team["workspace_id"])
            workspace = next((row for row in result.get("workspaces", [])
                              if str(row.get("workspace_id")) == str(team["workspace_id"])), None)
            if not workspace:
                raise TeamError("team_workspace_unavailable", "目标工作区暂不可见", retryable=True)
            context.checkpoint()
            report_phase(context.report, stage="manager_verify", state="success", message="当前管理身份已返回目标工作区权限证据")
            report_phase(context.report, stage="persist", state="running", message="正在保存工作区管理权限证据")
            with execution_common._store().transaction() as conn:
                execution_common._validate_gateway_fence(context, conn)
                execution_common._store().save_execution_receipt(
                    team["id"], request_key=f"reverify:{context.run_id}:{context.execution_id}",
                    workspace_id=team["workspace_id"], manager_account_id=context.account_id,
                    manager_revision=int(data["manager_revision"]), execution_fence=context.run_id,
                    kind="reverify", facts={"role": workspace.get("role", "unknown"),
                                           "can_manage": workspace.get("can_manage"),
                                           "capabilities": workspace.get("capabilities") or {}}, conn=conn,
                )
                saved = execution_common._store().update_team_runtime(
                    team["id"], changes={"role": workspace.get("role", "unknown"),
                                         "permissions": {"can_manage": workspace.get("can_manage"),
                                                         "capabilities": workspace.get("capabilities") or {}},
                                         "permission_verified_at": datetime.now(timezone.utc)},
                    manager_revision=int(data.get("manager_revision") or team["manager_revision"]), conn=conn,
                )
            if (int(saved["manager_account_id"]) != context.account_id
                    or int(saved["manager_revision"]) != int(team["manager_revision"])):
                return execution_common._success({"manager_changed": True}, message="旧母号权限回执已保存，继续当前身份")
            context.report(stage="persist", state="success", message="工作区管理权限证据已保存")
            return execution_common._success({"team_id": team["id"]}, message="Team 权限核验完成")
        except (OperationCancelled, gateway.OperationLeaseLost, *gateway.SETTLEMENT_CONTROL_ERRORS):
            raise
        except Exception as exc:
            return execution_common._failure(context, exc, "manager_verify")
