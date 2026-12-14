"""Team 任务的重跑、取消与终止命令。"""
from __future__ import annotations

from core.operations import task_gateway as gateway
from core.storage.teams import execution_tasks as task_storage
from core.teams.errors import TeamError
from core.teams import execution_common, submission


def retry_task(task, *, request_key=None):
    """任务中心与邀请 HTTP 共用同一持久幂等协调层。"""
    from core.teams import service
    data = dict(task.get("data") or {})
    if not data:
        latest = next((run for run in reversed(task.get("runs") or [])
                       if int(run.get("id") or 0) == int(task.get("last_run_id") or 0)), {})
        data = dict(latest.get("data") or {})
    if data.get("identity_child") and task.get("parent_task_id"):
        parent = execution_common._operations().get_task(int(task["parent_task_id"]))
        if parent:
            return retry_task(parent, request_key=request_key)
    if data.get("invitation_id"):
        return service.retry_task({**task, "data": data}, request_key)
    task_type = str(task.get("task_type") or "")
    if task_type == "team_member_roles":
        from core.teams.role_changes import retry_member_roles
        return retry_member_roles({**task, "data": data}, request_key=request_key)
    if task_type == "team_member_leave":
        from core.teams.member_leaves import retry_member_leaves
        return retry_member_leaves({**task, "data": data}, request_key=request_key)
    if task_type == "team_member_remove":
        from core.teams.member_removals import retry_member_removals
        return retry_member_removals({**task, "data": data}, request_key=request_key)
    if task_type not in {"team_probe", "team_sync", "team_reverify", "team_join_request"}:
        raise TeamError("parameter_invalid", "此 Team 任务不支持手动重跑", status=422)
    task_id = int(task["id"])
    path = f"/api/operations/{task_id}/retry"

    def action(conn):
        if task_type != "team_probe":
            service._team_or_error(task.get("team_id") or data["team_id"], conn=conn, for_update=True)
        run = task_storage.get_current_run_with_task_lock(conn, task_id)
        if run["status"] in execution_common._ACTIVE:
            return {"accepted": True, "reused": True, "task_id": task_id,
                    "run_id": int(run["id"]), "status": run["status"]}
        if task_type == "team_join_request":
            request_id = int(data.get("request_id") or data["join_request_id"])
            request = execution_common._store().create_retry_join_request(
                int(data["team_id"]), request_id, task_factory=submission.enqueue_operation, conn=conn,
            )
            return service._request(execution_common._store().get_join_request(int(data["team_id"]), request["id"], conn=conn))
        retried = execution_common._operations().retry_runtime_task(
            task_id, trigger="manual_retry", expected_previous_run_id=int(run["id"]),
            data={"retry_action": "manual_retry", "identity_task_id": None, "identity_run_id": None},
            conn=conn,
        )
        if task_type == "team_probe":
            execution_common._store().update_probe(int(data["probe_id"]), status="queued", stage="queued",
                                  task_id=task_id, run_id=int(retried["id"]), conn=conn)
        elif task_type == "team_sync":
            execution_common._store().update_team_runtime(int(data["team_id"]), changes={"last_sync_status": "queued"}, conn=conn)
        return {"accepted": True, "reused": False, "task_id": task_id,
                "run_id": int(retried["id"]), "status": "queued"}

    result = service._write(path, {"task_id": str(task_id)}, request_key, 202, action)
    gateway.notify_dispatch()
    return result


def _cancel_descendants(task_id, *, conn):
    rows = task_storage.read_cancellation_family(conn, task_id, execution_common.SOURCE_SYSTEM)
    for row in rows:
        if row["status"] in execution_common._ACTIVE:
            cancelled = execution_common._operations().request_run_cancel(
                int(row["last_run_id"]), reason="用户停止 Team 任务", conn=conn,
            )
            data = dict(row.get("data") or {})
            status = "cancelled" if cancelled["status"] == "cancelled" else "cancelling"
            if row["task_type"] == "team_join" and data.get("invitation_id"):
                invitation = execution_common._store().get_invitation(int(data["team_id"]), int(data["invitation_id"]), conn=conn)
                if invitation and int(invitation.get("last_run_id") or 0) == int(row["last_run_id"]):
                    execution_common._store().update_invitation(int(data["team_id"]), int(data["invitation_id"]), changes={
                        "execution_status": status, "active": status != "cancelled",
                        "waiting_reason_code": None,
                    }, conn=conn)
            elif row["task_type"] == "team_probe":
                execution_common._store().update_probe(int(data["probe_id"]), status="cancelled", conn=conn)
            elif row["task_type"] == "team_sync":
                execution_common._store().update_team_runtime(int(data["team_id"]),
                                             changes={"last_sync_status": "interrupted"}, conn=conn)
            elif row["task_type"] == "team_join_request":
                request_id = int(data.get("request_id") or data["join_request_id"])
                execution_common._store().update_join_request(int(data["team_id"]), request_id,
                                             changes={"status": "cancelled"}, conn=conn)
    return rows


def cancel_task(task):
    with execution_common._store().transaction() as conn:
        rows = _cancel_descendants(int(task["id"]), conn=conn)
    gateway.notify_dispatch()
    return {"ok": True, "state": "cancelling", "running": any(row["status"] == "running" for row in rows),
            "message": "已记录 Team 停止请求，已确认成果与业务占用保留"}


def terminate_task(task):
    # 子动作协作式停止，当前任务沿用统一明确终止及资源回收语义。
    cancel_task(task)
    return gateway.default_operation_terminate(execution_common._operations().get_task(int(task["id"])) or task)
