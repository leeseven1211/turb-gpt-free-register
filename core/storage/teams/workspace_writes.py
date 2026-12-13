"""Team 工作区探测、绑定、修订和删除。"""
from __future__ import annotations

from datetime import timedelta

from core.storage import postgres, records


def create_probe(*, manager_account_id, target_workspace_id=None, task_id=None, run_id=None,
                 task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        account = r._one(db, f"SELECT id FROM {r.table(records.ACCOUNTS.name)} WHERE id=%s", (int(manager_account_id),))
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
            FROM {r.table('team_binding_probes')} p JOIN {r.table(records.ACCOUNTS.name)} a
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
              completed, completed + timedelta(minutes=10) if status == "success" else None, int(probe_id)))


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


def bind_team(*, manager_account_id, workspace_id, probe_id, probe_revision, display_name=None,
              planned_member_limit=None, task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r._lock_account(db, manager_account_id)
        records.advisory_xact_lock(db, f"team-workspace:{postgres.schema_name()}:{workspace_id}")
        workspace, probe = _validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
                                            manager_account_id=manager_account_id, workspace_id=workspace_id)
        existing = r._one(db, f"SELECT id FROM {r.table('team_workspaces')} WHERE workspace_id=%s", (workspace_id,))
        if existing:
            r._error("team_already_bound", "工作区已绑定", existing_team_id=str(existing["id"]))
        # 先核验账号已有关系，再创建工作区，避免暂时创建的新行影响归属查询。
        if not _claim_ownership_available(db, manager_account_id):
            r._error("already_in_another_team", "母账号已属其他Team")
        row = r._one(db, f"""
            INSERT INTO {r.table('team_workspaces')} (workspace_id,manager_account_id,name,display_name,
              role,purchased_seats,planned_member_limit,last_sync_status,permission_verified_at,permissions)
            VALUES (%s,%s,%s,%s,%s,%s,%s,'queued',%s,%s::jsonb) RETURNING *
        """, (workspace_id, int(manager_account_id), workspace.get("name"), display_name,
              workspace.get("role", "unknown"), workspace.get("purchased_seats"), planned_member_limit,
              probe["completed_at"], r._json(workspace.get("capabilities") or {})))
        if not r._claim_ownership(db, manager_account_id, row["id"], kind="manager"):
            r._error("already_in_another_team", "母账号已属其他Team")
        payload = {"team_id": row["id"], "workspace_id": workspace_id,
                   "manager_account_id": int(manager_account_id), "manager_revision": row["manager_revision"]}
        refs, outbox = r._task_and_outbox(db, "team_sync", "team", row["id"], payload,
                                       task_factory=task_factory, dedupe_key=f"team-initial-sync:{row['id']}")
        return {"team": row, "outbox": outbox, "sync": refs}


def _claim_ownership_available(db, account_id):
    from core.storage.teams import repository as r

    if _unlinked_email_conflict(db, account_id):
        return False
    return r._one(db, f"""
        SELECT 1 FROM {r.table('team_account_ownership')} WHERE account_id=%s
        UNION ALL SELECT 1 FROM {r.table('team_workspaces')} WHERE manager_account_id=%s
        UNION ALL SELECT 1 FROM {r.table('team_members')} WHERE account_id=%s AND membership_state='joined'
        UNION ALL SELECT 1 FROM {r.table('team_invitations')} WHERE account_id=%s AND
          (active OR invitation_state='pending' OR membership_state='joined' OR seat_reserved OR
           execution_status IN ('queued','running','waiting','cancelling','settling','stopping'))
        LIMIT 1
    """, (int(account_id), int(account_id), int(account_id), int(account_id))) is None


def _unlinked_email_conflict(db, account_id, *, team_id=None):
    """账号晚于远端事实入库时，按唯一规范邮箱补足跨 Team 原子占用检查。"""
    from core.storage.teams import repository as r

    return r._one(db, f"""
        WITH target AS (
          SELECT lower(btrim(COALESCE(email,''))) AS email FROM {r.table(records.ACCOUNTS.name)} WHERE id=%s
        ), unique_target AS (
          SELECT t.email FROM target t WHERE (
            SELECT count(*) FROM {r.table(records.ACCOUNTS.name)} a WHERE lower(btrim(COALESCE(a.email,'')))=t.email
          )=1
        )
        SELECT 1 FROM {r.table('team_members')} m JOIN unique_target t ON lower(btrim(COALESCE(m.email,'')))=t.email
          WHERE m.account_id IS NULL AND m.membership_state='joined' AND (%s::bigint IS NULL OR m.team_id<>%s)
        UNION ALL
        SELECT 1 FROM {r.table('team_invitations')} i JOIN unique_target t ON lower(btrim(COALESCE(i.email_snapshot,'')))=t.email
          WHERE i.account_id IS NULL AND (%s::bigint IS NULL OR i.team_id<>%s)
            AND (i.active OR i.seat_reserved OR i.invitation_state='pending' OR i.membership_state='joined')
        LIMIT 1
    """, (int(account_id), team_id, team_id, team_id, team_id)) is not None


def patch_team(team_id, *, expected_revision, changes, probe_id=None, probe_revision=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        if changes.get("manager_account_id") is not None:
            r._lock_account(db, changes["manager_account_id"])
        team = r._require_team(db, team_id, lock=True)
        if team["revision"] != int(expected_revision):
            r._error("revision_conflict", "Team 版本变化", revision=team["revision"])
        values = {key: changes[key] for key in ("display_name", "planned_member_limit") if key in changes}
        manager = changes.get("manager_account_id")
        if manager is not None and int(manager) != team["manager_account_id"]:
            from core.storage.operations import common as operation_common
            tasks = operation_common._table("operation_tasks")
            runs = operation_common._table("operation_runs")
            present = r._one(db, "SELECT to_regclass(%s) IS NOT NULL AND to_regclass(%s) IS NOT NULL AS ready",
                           (tasks, runs))["ready"]
            if present and r._one(db, f"""
                SELECT 1 FROM {tasks} t JOIN {runs} r ON r.id=t.last_run_id
                WHERE t.team_id=%s AND t.account_id=%s AND t.task_type='team_member_leave'
                  AND t.source_system='team_management' AND r.status=ANY(%s::text[]) LIMIT 1
            """, (int(team_id), int(manager), list(r.ACTIVE_STATUSES))):
                r._error("team_member_leave_in_progress", "该账号正在退出工作区，完成后再选择管理母号")
            workspace, probe = _validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
                                                manager_account_id=manager, workspace_id=team["workspace_id"])
            if not r._claim_ownership(db, manager, team_id, kind="manager"):
                r._error("already_in_another_team", "母账号已属其他Team")
            values.update(manager_account_id=int(manager), manager_revision=team["manager_revision"] + 1,
                          role=workspace.get("role", "unknown"), permissions=workspace.get("capabilities") or {},
                          permission_verified_at=probe["completed_at"])
        assignments, parameters = [], []
        for key, value in values.items():
            assignments.append(f"{key}=%s" + ("::jsonb" if key == "permissions" else ""))
            parameters.append(r._json(value) if key == "permissions" else value)
        assignments.extend(["revision=revision+1", "updated_at=now()"])
        return r._one(db, f"UPDATE {r.table('team_workspaces')} SET {','.join(assignments)} WHERE id=%s RETURNING *",
                    (*parameters, int(team_id)))


def delete_team(team_id, *, expected_revision, conn=None):
    """原子清理工作区与本地管理关联，保留账号、请求回执及原生操作历史。"""
    from core.storage.teams import repository as r

    from core.storage.operations import common as operation_common

    team_id = int(team_id)
    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if team["revision"] != int(expected_revision):
            r._error("revision_conflict", "Team 版本已变化，请刷新后再删除。", revision=team["revision"])

        # 出站投递先领取租约后写原生任务。先锁出站行，再读执行状态，覆盖刚完成的投递。
        outbox = r.table("team_outbox")
        predicate = "(aggregate_type='team' AND aggregate_id=%s) OR payload->>'team_id'=%s"
        outbox_args = (team_id, str(team_id))
        deliveries = r._all(db, f"""
            SELECT status,payload->>'run_id' AS run_id FROM {outbox}
            WHERE {predicate} ORDER BY id FOR UPDATE
        """, outbox_args)
        # 带原生 Run 的 pending 记录是幂等投递副本，是否活跃以原生 Run 为准。
        active_outbox = any(row["status"] == "processing" or
                            (row["status"] == "pending" and not row["run_id"]) for row in deliveries)
        tasks = operation_common._table("operation_tasks")
        runs = operation_common._table("operation_runs")
        states = list(r.ACTIVE_STATUSES)
        operations_exist = r._one(db, "SELECT to_regclass(%s) IS NOT NULL AS present", (tasks,))["present"]
        active_operation = operations_exist and r._one(db, f"""
            SELECT 1 FROM {tasks} t
            WHERE t.team_id=%s AND (
                t.status=ANY(%s) OR EXISTS (SELECT 1 FROM {runs} r WHERE r.task_id=t.id AND r.status=ANY(%s))
            ) LIMIT 1
        """, (team_id, states, states))
        requests = r.table("team_join_requests")
        active_join = r._one(db, f"""
            SELECT 1 FROM {requests} WHERE team_id=%s AND status IN ('preparing','queued','running','waiting')
            LIMIT 1
        """, (team_id,))
        if active_outbox or active_operation or active_join:
            r._error("team_active_tasks", "工作区仍有未完成的 Team 任务，请在任务结束后再删除。")

        with db.cursor() as cur:
            cur.execute(f"DELETE FROM {outbox} WHERE {predicate}", outbox_args)
            cur.execute(f"DELETE FROM {r.table('team_join_request_items')} "
                        f"WHERE request_id IN (SELECT id FROM {requests} WHERE team_id=%s)", (team_id,))
            for relation in ("team_execution_receipts", "team_account_ownership", "team_auth_contexts",
                             "team_members", "team_invitations", "team_join_requests"):
                cur.execute(f"DELETE FROM {r.table(relation)} WHERE team_id=%s", (team_id,))
            cur.execute(f"DELETE FROM {r.table('team_workspaces')} WHERE id=%s", (team_id,))
