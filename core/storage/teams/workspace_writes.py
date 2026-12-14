"""Team 工作区写入、账号占用与观测更新。"""
from __future__ import annotations

UNSET = object()


def _lock_account(conn, account_id):
    # 同一个账号的跨工作区业务占用先串行，再取得 Team 行锁，避免跨 Team 写入竞态。
    from core.storage.teams import repository as r

    r.records.advisory_xact_lock(conn, f"team-account:{r.postgres.schema_name()}:{int(account_id)}")


def _require_team(conn, team_id, *, lock=False):
    from core.storage.teams import repository as r

    row = r._one(conn, f"SELECT * FROM {r.table('team_workspaces')} WHERE id=%s" +
               (" FOR UPDATE" if lock else ""), (int(team_id),))
    if row is None:
        r._error("team_not_found", "Team 不存在", status=404)
    return row


def _claim_ownership(conn, account_id, team_id, *, kind, invitation_id=None):
    from core.storage.teams import repository as r

    r._lock_account(conn, account_id)
    if r._unlinked_email_conflict(conn, account_id, team_id=team_id):
        return False
    conflict = r._one(conn, f"""
        SELECT team_id FROM {r.table('team_account_ownership')} WHERE account_id=%s AND team_id<>%s
        UNION ALL SELECT id AS team_id FROM {r.table('team_workspaces')}
          WHERE manager_account_id=%s AND id<>%s
        UNION ALL SELECT team_id FROM {r.table('team_members')}
          WHERE account_id=%s AND team_id<>%s AND membership_state='joined'
        UNION ALL SELECT team_id FROM {r.table('team_invitations')}
          WHERE account_id=%s AND team_id<>%s
            AND (active OR invitation_state='pending' OR membership_state='joined' OR seat_reserved OR
              execution_status IN ('queued','running','waiting','cancelling','settling','stopping'))
        LIMIT 1
    """, (int(account_id), int(team_id), int(account_id), int(team_id), int(account_id), int(team_id),
          int(account_id), int(team_id)))
    if conflict:
        return False
    claimed = r._one(conn, f"""
        INSERT INTO {r.table('team_account_ownership')} (account_id,team_id,kind,invitation_id)
        VALUES (%s,%s,%s,%s)
        ON CONFLICT(account_id) DO UPDATE SET kind=EXCLUDED.kind,
          invitation_id=COALESCE(EXCLUDED.invitation_id,{r.table('team_account_ownership')}.invitation_id),
          absent_complete_count=0,updated_at=now()
        WHERE {r.table('team_account_ownership')}.team_id=EXCLUDED.team_id RETURNING *
    """, (int(account_id), int(team_id), kind, invitation_id))
    return claimed is not None


def bind_team(*, manager_account_id, workspace_id, probe_id, probe_revision, display_name=None,
              planned_member_limit=None, task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r._lock_account(db, manager_account_id)
        r.records.advisory_xact_lock(db, f"team-workspace:{r.postgres.schema_name()}:{workspace_id}")
        workspace, probe = r._validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
                                            manager_account_id=manager_account_id, workspace_id=workspace_id)
        existing = r._one(db, f"SELECT id FROM {r.table('team_workspaces')} WHERE workspace_id=%s", (workspace_id,))
        if existing:
            r._error("team_already_bound", "工作区已绑定", existing_team_id=str(existing["id"]))
        # 先核验账号已有关系，再创建工作区，避免暂时创建的新行影响归属查询。
        if not r._claim_ownership_available(db, manager_account_id):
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

    if r._unlinked_email_conflict(db, account_id):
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
          SELECT lower(btrim(COALESCE(email,''))) AS email FROM {r.table(r.records.ACCOUNTS.name)} WHERE id=%s
        ), unique_target AS (
          SELECT t.email FROM target t WHERE (
            SELECT count(*) FROM {r.table(r.records.ACCOUNTS.name)} a WHERE lower(btrim(COALESCE(a.email,'')))=t.email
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
            if present and r._one(db, f"""
                SELECT 1 FROM {tasks} t JOIN {runs} r ON r.id=t.last_run_id
                WHERE t.team_id=%s AND t.task_type='team_member_remove'
                  AND t.data->'member'->>'account_id'=%s
                  AND t.source_system='team_management' AND r.status=ANY(%s::text[]) LIMIT 1
            """, (int(team_id), str(manager), list(r.ACTIVE_STATUSES))):
                r._error("team_member_remove_in_progress", "该账号正在被移出工作区，完成后再选择管理母号")
            workspace, probe = r._validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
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
    from core.storage.operations import common as operation_common
    from core.storage.teams import repository as r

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


def update_team_runtime(team_id, *, changes, manager_revision=None, conn=None):
    from core.storage.teams import repository as r

    allowed = {"last_sync_status", "permission_verified_at", "permissions", "role"}
    if set(changes) - allowed:
        raise ValueError("运行更新包含未授权字段")
    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if manager_revision is not None and team["manager_revision"] != int(manager_revision):
            return team
        assignments, values = [], []
        for key, value in changes.items():
            assignments.append(f"{key}=permissions || %s::jsonb" if key == "permissions" else f"{key}=%s")
            values.append(r._json(value) if key == "permissions" else value)
        if not assignments:
            return team
        return r._one(db, f"UPDATE {r.table('team_workspaces')} SET {','.join(assignments)},updated_at=now() WHERE id=%s RETURNING *",
                    (*values, int(team_id)))


def update_team_observation(team_id, *, availability=UNSET, last_sync_error=UNSET,
                            latest_sync_task=UNSET, manager_revision=None, conn=None):
    """合并同步核验证据，保留权限字段并拒绝旧管理身份的结果。"""
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if manager_revision is not None and team["manager_revision"] != int(manager_revision):
            return team
        permissions = dict(team["permissions"] or {})
        if availability is not r.UNSET:
            previous = permissions.get("availability") or {}
            previous_at = permissions.get("availability_observed_at") or previous.get("checked_at")
            observed_at = (availability or {}).get("checked_at")
            if previous_at and observed_at:
                old_time = r.datetime.fromisoformat(str(previous_at).replace("Z", "+00:00"))
                new_time = r.datetime.fromisoformat(str(observed_at).replace("Z", "+00:00"))
                if new_time < old_time:
                    return team
            if observed_at:
                permissions["availability_observed_at"] = observed_at
            # 成员已退出后可能无法再次取证，保留原停用证据及其真实核验时间。
            if previous.get("status") == "deactivated" and (availability or {}).get("status") == "unknown":
                availability = previous
            permissions["availability"] = availability
        if last_sync_error is not r.UNSET:
            permissions["last_sync_error"] = last_sync_error
        if latest_sync_task is not r.UNSET:
            permissions["latest_sync_task"] = latest_sync_task
        return r.update_team_runtime(
            team_id, changes={"permissions": permissions},
            manager_revision=manager_revision, conn=db,
        )
