"""工作区同步证据与可用性核验。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.storage.teams.work_unit import unit
from core.teams.errors import TeamError
from core.teams import execution_common


def _snapshot(context, team, *, adapter=None):
    """完整远端证据与原身份回执分开保存，旧母号不能覆盖新快照。"""
    store = execution_common._store()
    adapter = adapter or execution_common.remote_adapter()
    context.checkpoint()
    requested_at = datetime.now(timezone.utc)
    result = adapter.snapshot(context.account_id, team["workspace_id"])
    workspace = result.get("workspace") or {}
    returned_workspace = workspace.get("workspace_id") or workspace.get("id") or result.get("workspace_id")
    if returned_workspace and str(returned_workspace) != str(team["workspace_id"]):
        raise TeamError("team_workspace_mismatch", "远端工作区与任务目标不符", retryable=True)
    context.checkpoint()
    kwargs = {}
    if "purchased_seats" in result:
        kwargs["purchased_seats"] = result["purchased_seats"]
    if workspace.get("name") is not None:
        kwargs["name"] = workspace["name"]
    with store.write_scope() as conn:
        execution_common._validate_gateway_fence(context, conn)
        unit(conn).save_execution_receipt(
            team["id"], request_key=f"snapshot:{context.run_id}:{context.execution_id}",
            workspace_id=team["workspace_id"], manager_account_id=context.account_id,
            manager_revision=team["manager_revision"], execution_fence=context.run_id, kind="sync",
            facts={"members_complete": result.get("members_complete") is True,
                   "invitations_complete": result.get("invitations_complete") is True,
                   "members": result.get("members"), "invitations": result.get("invitations"),
                   "purchased_seats": result.get("purchased_seats"),
                   "workspace": result.get("workspace"),
                   "observed_at": requested_at.isoformat(),
                   "run_id": context.run_id, "execution_id": context.execution_id},
        )
        saved = unit(conn).apply_sync_snapshot(
            team["id"], workspace_id=team["workspace_id"], manager_account_id=context.account_id,
            manager_revision=team["manager_revision"], members=result.get("members"),
            invitations=result.get("invitations"), members_complete=result.get("members_complete") is True,
            invitations_complete=result.get("invitations_complete") is True,
            observed_at=requested_at,
            task_id=context.task_id, run_id=context.run_id, **kwargs,
        )
    return {**saved, "_snapshot_result": result}


def _save_sync_observation(context, team, *, status, snapshot=None, error=None, stage=None):
    """同步结果与工作区可用性分别保存，成员核验不替代旧名单。"""
    from core.teams.workspace_status import check_workspace_availability

    store = execution_common._store()
    availability = check_workspace_availability(
        context, team, adapter=execution_common.remote_adapter(), store=store,
        snapshot=snapshot, error=error,
    )
    data = execution_common._data(context)
    task = {
        "task_id": str(data.get("coordinator_task_id") or context.task_id),
        "run_id": str(data.get("coordinator_run_id") or context.run_id),
        "status": status,
    }
    info = execution_common._error_info(error, stage) if error is not None else None
    if info is not None:
        info = {key: info[key] for key in ("code", "message", "stage", "retryable")}
        if isinstance(error, TeamError):
            info["message"] = error.message
    context.checkpoint()
    with store.write_scope() as conn:
        execution_common._validate_gateway_fence(context, conn)
        return unit(conn).update_team_observation(
            team["id"], availability=availability, last_sync_error=info,
            latest_sync_task=task, manager_revision=team["manager_revision"],
        )
