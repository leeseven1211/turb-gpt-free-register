"""固定成员名单的分页保存与重跑受理。"""

from core.storage.teams.execution_tasks import get_current_run_with_task_lock
from core.teams import execution_common as execution


def member_pages(items):
    """业务名单按页保存，避免通用任务诊断列表上限截断固定目标。"""
    return {str(index // 100): items[index:index + 100] for index in range(0, len(items), 100)}


def retry_member_action(task, *, request_key, reset_data):
    from core.teams import service

    task_id = int(task["id"])

    def action(conn):
        service._team_or_error(task.get("team_id") or task["data"]["team_id"], conn=conn, for_update=True)
        run = get_current_run_with_task_lock(conn, task_id)
        if run["status"] in execution._ACTIVE:
            return {"accepted": True, "reused": True, "task_id": task_id,
                    "run_id": int(run["id"]), "status": run["status"]}
        retried = execution._operations().retry_runtime_task(
            task_id, trigger="manual_retry", expected_previous_run_id=int(run["id"]), data=reset_data, conn=conn,
        )
        return {"accepted": True, "reused": False, "task_id": task_id,
                "run_id": int(retried["id"]), "status": "queued"}

    return service._write(f"/api/operations/{task_id}/retry", {"task_id": str(task_id)}, request_key, 202, action)
