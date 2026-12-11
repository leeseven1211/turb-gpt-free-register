"""Team 绑定探测及工作区授权校验。"""
from __future__ import annotations


def create_probe(*, manager_account_id, target_workspace_id=None, task_id=None, run_id=None,
                 task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        account = r._one(db, f"SELECT id FROM {r.table(r.records.ACCOUNTS.name)} WHERE id=%s", (int(manager_account_id),))
        if account is None:
            r._error("account_not_found", "母账号不存在", status=404)
        row = r._one(db, f"""
            INSERT INTO {r.table('team_binding_probes')}(manager_account_id,target_workspace_id,task_id,run_id)
            VALUES (%s,%s,%s,%s) RETURNING *
        """, (int(manager_account_id), target_workspace_id, task_id, run_id))
        if task_factory:
            refs, _ = r._task_and_outbox(db, "team_probe", "probe", row["id"],
                                       {"probe_id": row["id"], "manager_account_id": int(manager_account_id),
                                        "target_workspace_id": target_workspace_id}, task_factory=task_factory)
            row = r._one(db, f"UPDATE {r.table('team_binding_probes')} SET task_id=%s,run_id=%s WHERE id=%s RETURNING *",
                       (refs.get("task_id"), refs.get("run_id"), row["id"]))
        return row


def get_probe(probe_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        return r._one(db, f"""
            SELECT p.*,a.email AS manager_email,a.archived AS manager_archived
            FROM {r.table('team_binding_probes')} p JOIN {r.table(r.records.ACCOUNTS.name)} a
            ON a.id=p.manager_account_id WHERE p.id=%s
        """, (int(probe_id),))


def update_probe(probe_id, *, status, stage=None, workspaces=None, task_id=None, run_id=None,
                 error_info=None, expected_revision=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        row = r._one(db, f"SELECT * FROM {r.table('team_binding_probes')} WHERE id=%s FOR UPDATE", (int(probe_id),))
        if row is None:
            r._error("probe_not_found", "探测不存在", status=404)
        if expected_revision is not None and row["revision"] != int(expected_revision):
            r._error("probe_revision_conflict", "探测版本变化")
        completed = r._now() if status in {"success", "failed", "cancelled", "interrupted"} else None
        workspaces = workspaces if workspaces is not None else row["workspaces"]
        candidates = [item for item in workspaces if item.get("workspace_type") == "team" and item.get("can_manage") is True]
        suggested = candidates[0]["workspace_id"] if status == "success" and len(candidates) == 1 else None
        return r._one(db, f"""
            UPDATE {r.table('team_binding_probes')} SET status=%s,stage=COALESCE(%s,stage),
              workspaces=%s::jsonb,task_id=COALESCE(%s,task_id),run_id=COALESCE(%s,run_id),
              error_info=%s::jsonb,suggested_workspace_id=%s,completed_at=%s,expires_at=%s,
              revision=revision+1,updated_at=now() WHERE id=%s RETURNING *
        """, (status, stage, r._json(workspaces), task_id, run_id, r._json(error_info), suggested,
              completed, completed + r.timedelta(minutes=10) if status == "success" else None, int(probe_id)))


def _validate_probe(db, *, probe_id, probe_revision, manager_account_id, workspace_id):
    from core.storage.teams import repository as r

    probe = r._one(db, f"SELECT * FROM {r.table('team_binding_probes')} WHERE id=%s FOR SHARE", (int(probe_id),))
    if probe is None:
        r._error("probe_not_found", "探测不存在", status=404)
    if probe["revision"] != int(probe_revision):
        r._error("probe_revision_conflict", "探测版本变化")
    if probe["status"] != "success":
        r._error("probe_not_ready", "等待探测完成")
    if not probe["expires_at"] or probe["expires_at"] <= r._now():
        r._error("probe_expired", "探测已过期")
    if probe["manager_account_id"] != int(manager_account_id):
        r._error("probe_identity_mismatch", "探测身份不符")
    workspace = next((item for item in probe["workspaces"] if item.get("workspace_id") == workspace_id), None)
    if not workspace or workspace.get("workspace_type") != "team":
        r._error("probe_identity_mismatch", "探测工作区不符")
    if workspace.get("can_manage") is not True:
        r._error("manager_permission_unconfirmed", "管理权限待核验")
    return workspace, probe
