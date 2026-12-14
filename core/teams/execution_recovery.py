"""按持久 Run 修复 Team 业务投影和中断任务。"""
from __future__ import annotations

from core.storage.teams import execution_projection as projection_storage
from core.teams import execution_common


def reconcile_execution_projections(*, recover=False) -> int:
    """从持久当前 Run 收口业务执行投影，保留账号归属与未知结果占位。"""
    changed = 0
    with execution_common._store().transaction() as conn:
        for row in projection_storage.lock_finished_invitation_runs(conn):
            status = execution_common._public_execution_status(row["status"])
            execution_common._store().update_invitation(row["team_id"], row["id"], changes={
                "execution_status": status, "active": False, "waiting_reason_code": None,
                "reason_code": row["error_code"] or ("team_execution_lost" if status == "interrupted" else None),
                "error_message": None,
            }, conn=conn)
            changed += 1
        changed += projection_storage.settle_terminal_projections(conn)
        if recover:
            for task in projection_storage.lock_interrupted_tasks(conn, execution_common.SOURCE_SYSTEM):
                data = dict(task.get("data") or {})
                recovery_data = {"identity_run_id": None, "identity_task_id": None, "intent_fence": None,
                                 "invite_run_id": None, "accept_run_id": None}
                if task["task_type"] in {"team_member_roles", "team_member_leave", "team_member_remove"}:
                    previous_data = dict(task.get("run_data") or {})
                    round_key = {"team_member_roles": "role_round_run_id",
                                 "team_member_leave": "leave_round_run_id",
                                 "team_member_remove": "remove_round_run_id"}[task["task_type"]]
                    recovery_data[round_key] = previous_data.get(round_key) or task["run_id"]
                run = execution_common._operations().retry_runtime_task(task["id"], trigger="startup_recovery",
                    expected_previous_run_id=task["run_id"],
                    data=recovery_data, conn=conn)
                if task["task_type"] == "team_join":
                    execution_common._store().update_invitation(task["team_id"], int(data["invitation_id"]), changes={
                        "last_task_id": task["id"], "last_run_id": run["id"], "execution_status": "queued", "active": True,
                    }, conn=conn)
                elif task["task_type"] == "team_probe":
                    execution_common._store().update_probe(int(data["probe_id"]), status="queued",
                                          task_id=task["id"], run_id=run["id"], conn=conn)
                elif task["task_type"] == "team_sync":
                    execution_common._store().update_team_runtime(task["team_id"], changes={"last_sync_status": "queued"}, conn=conn)
                elif task["task_type"] == "team_join_request":
                    execution_common._store().update_join_request(task["team_id"], int(data.get("request_id") or data["join_request_id"]),
                                                 changes={"task_id": task["id"], "run_id": run["id"], "status": "queued"}, conn=conn)
                changed += 1
    return changed
