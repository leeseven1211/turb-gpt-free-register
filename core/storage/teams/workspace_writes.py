"""Team 工作区写入、账号占用与观测更新。"""
from __future__ import annotations

import json
from sqlalchemy import and_, any_, delete, func, literal, or_, select, union_all, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.domain_commands import all_rows, columns, execute, json_value, one
from core.storage.orm.team_entities import (
    TeamWorkspace as Workspace, TeamOwnership as Ownership, TeamOutbox as Outbox,
    TeamJoinRequest as Request, TeamJoinItem as Item, TeamExecutionReceipt, TeamMember, TeamInvitation,
)
from core.storage.orm.domain_entities import TeamAuthContext
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.operation_entities import OperationTask as Task, OperationRun as Run


UNSET = object()


def _lock_account(conn, account_id):
    # 同一个账号的跨工作区业务占用先串行，再取得 Team 行锁，避免跨 Team 写入竞态。
    from core.storage.teams import repository as r

    r.records.advisory_xact_lock(conn, f"team-account:{r.postgres.schema_name()}:{int(account_id)}")


def _require_team(conn, team_id, *, lock=False):
    from core.storage.teams import repository as r

    statement = select(*columns(Workspace)).where(Workspace.id == int(team_id))
    row = one(conn, statement.with_for_update() if lock else statement)
    if row is None:
        r._error("team_not_found", "Team 不存在", status=404)
    return row


def _claim_ownership(conn, account_id, team_id, *, kind, invitation_id=None):
    from core.storage.teams import repository as r

    r._lock_account(conn, account_id)
    if r._unlinked_email_conflict(conn, account_id, team_id=team_id):
        return False
    conflict = one(conn, union_all(
        select(Ownership.team_id).where(Ownership.account_id == int(account_id), Ownership.team_id != int(team_id)),
        select(Workspace.id.label("team_id")).where(Workspace.manager_account_id == int(account_id), Workspace.id != int(team_id)),
        select(TeamMember.team_id).where(TeamMember.account_id == int(account_id), TeamMember.team_id != int(team_id), TeamMember.membership_state == "joined"),
        select(TeamInvitation.team_id).where(TeamInvitation.account_id == int(account_id), TeamInvitation.team_id != int(team_id),
            or_(TeamInvitation.active, TeamInvitation.invitation_state == "pending", TeamInvitation.membership_state == "joined",
                TeamInvitation.seat_reserved, TeamInvitation.execution_status.in_(r.ACTIVE_STATUSES))),
    ).limit(1))
    if conflict:
        return False
    statement = insert(Ownership).values(account_id=int(account_id), team_id=int(team_id), kind=kind, invitation_id=invitation_id)
    claimed = one(conn, statement.on_conflict_do_update(index_elements=[Ownership.account_id],
        set_={"kind": statement.excluded.kind,
              "invitation_id": func.coalesce(statement.excluded.invitation_id, Ownership.invitation_id),
              "absent_complete_count": 0, "updated_at": func.now()},
        where=Ownership.team_id == statement.excluded.team_id).returning(*columns(Ownership)))
    return claimed is not None


def bind_team(*, manager_account_id, workspace_id, probe_id, probe_revision, display_name=None,
              planned_member_limit=None, task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r._lock_account(db, manager_account_id)
        r.records.advisory_xact_lock(db, f"team-workspace:{r.postgres.schema_name()}:{workspace_id}")
        workspace, probe = r._validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
                                            manager_account_id=manager_account_id, workspace_id=workspace_id)
        existing = one(db, select(Workspace.id).where(Workspace.workspace_id == workspace_id))
        if existing:
            r._error("team_already_bound", "工作区已绑定", existing_team_id=str(existing["id"]))
        # 先核验账号已有关系，再创建工作区，避免暂时创建的新行影响归属查询。
        if not r._claim_ownership_available(db, manager_account_id):
            r._error("already_in_another_team", "母账号已属其他Team")
        row = one(db, insert(Workspace).values(workspace_id=workspace_id, manager_account_id=int(manager_account_id),
            name=workspace.get("name"), display_name=display_name, role=workspace.get("role", "unknown"),
            purchased_seats=workspace.get("purchased_seats"), planned_member_limit=planned_member_limit,
            last_sync_status="queued", permission_verified_at=probe["completed_at"],
            permissions=json.loads(r._json(workspace.get("capabilities") or {}))).returning(*columns(Workspace)))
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
    return one(db, union_all(
        select(literal(1)).select_from(Ownership).where(Ownership.account_id == int(account_id)),
        select(literal(1)).select_from(Workspace).where(Workspace.manager_account_id == int(account_id)),
        select(literal(1)).select_from(TeamMember).where(TeamMember.account_id == int(account_id), TeamMember.membership_state == "joined"),
        select(literal(1)).select_from(TeamInvitation).where(TeamInvitation.account_id == int(account_id),
            or_(TeamInvitation.active, TeamInvitation.invitation_state == "pending", TeamInvitation.membership_state == "joined",
                TeamInvitation.seat_reserved, TeamInvitation.execution_status.in_(r.ACTIVE_STATUSES))),
    ).limit(1)) is None


def _unlinked_email_conflict(db, account_id, *, team_id=None):
    """账号晚于远端事实入库时，按唯一规范邮箱补足跨 Team 原子占用检查。"""
    from core.storage.teams import repository as r

    normalize = lambda field: func.lower(func.btrim(func.coalesce(field, "")))
    target = select(normalize(Account.email).label("email")).where(Account.id == int(account_id)).cte("target")
    matches = select(func.count()).select_from(Account).where(normalize(Account.email) == target.c.email).correlate(target)
    unique_target = select(target.c.email).where(matches.scalar_subquery() == 1).cte("unique_target")
    member = select(literal(1)).select_from(TeamMember).join(unique_target, normalize(TeamMember.email) == unique_target.c.email).where(
        TeamMember.account_id.is_(None), TeamMember.membership_state == "joined")
    invitation = select(literal(1)).select_from(TeamInvitation).join(unique_target,
        normalize(TeamInvitation.email_snapshot) == unique_target.c.email).where(TeamInvitation.account_id.is_(None),
            or_(TeamInvitation.active, TeamInvitation.seat_reserved, TeamInvitation.invitation_state == "pending", TeamInvitation.membership_state == "joined"))
    if team_id is not None:
        member = member.where(TeamMember.team_id != team_id)
        invitation = invitation.where(TeamInvitation.team_id != team_id)
    return one(db, union_all(member, invitation).limit(1)) is not None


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
            active_base = select(Task.id).join(Run, Run.id == Task.last_run_id).where(Task.team_id == int(team_id),
                Task.source_system == "team_management", Run.status == any_(list(r.ACTIVE_STATUSES))).limit(1)
            if present and one(db, active_base.where(Task.account_id == int(manager), Task.task_type == "team_member_leave"), schema=operation_common._schema_name()):
                r._error("team_member_leave_in_progress", "该账号正在退出工作区，完成后再选择管理母号")
            if present and one(db, active_base.where(Task.task_type == "team_member_remove", Task.data["member"]["account_id"].astext == str(manager)),
                               schema=operation_common._schema_name()):
                r._error("team_member_remove_in_progress", "该账号正在被移出工作区，完成后再选择管理母号")
            workspace, probe = r._validate_probe(db, probe_id=probe_id, probe_revision=probe_revision,
                                                manager_account_id=manager, workspace_id=team["workspace_id"])
            if not r._claim_ownership(db, manager, team_id, kind="manager"):
                r._error("already_in_another_team", "母账号已属其他Team")
            values.update(manager_account_id=int(manager), manager_revision=team["manager_revision"] + 1,
                          role=workspace.get("role", "unknown"), permissions=workspace.get("capabilities") or {},
                          permission_verified_at=probe["completed_at"])
        if "permissions" in values:
            values["permissions"] = json_value(json.loads(r._json(values["permissions"])))
        return one(db, update(Workspace).where(Workspace.id == int(team_id)).values(
            **values, revision=Workspace.revision + 1, updated_at=func.now()).returning(*columns(Workspace)))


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
        deliveries = all_rows(db, select(Outbox.status, Outbox.payload["run_id"].astext.label("run_id")).where(or_(
            (Outbox.aggregate_type == "team") & (Outbox.aggregate_id == team_id), Outbox.payload["team_id"].astext == str(team_id)))
            .order_by(Outbox.id).with_for_update())
        # 带原生 Run 的 pending 记录是幂等投递副本，是否活跃以原生 Run 为准。
        active_outbox = any(row["status"] == "processing" or
                            (row["status"] == "pending" and not row["run_id"]) for row in deliveries)
        tasks = operation_common._table("operation_tasks")
        runs = operation_common._table("operation_runs")
        states = list(r.ACTIVE_STATUSES)
        operations_exist = r._one(db, "SELECT to_regclass(%s) IS NOT NULL AS present", (tasks,))["present"]
        active_run = select(Run.id).where(Run.task_id == Task.id, Run.status == any_(states)).exists()
        active_operation = operations_exist and one(db, select(Task.id).where(Task.team_id == team_id,
            or_(Task.status == any_(states), active_run)).limit(1), schema=operation_common._schema_name())
        requests = r.table("team_join_requests")
        active_join = one(db, select(Request.id).where(
            Request.team_id == team_id, Request.status.in_(("preparing", "queued", "running", "waiting"))).limit(1))
        if active_outbox or active_operation or active_join:
            r._error("team_active_tasks", "工作区仍有未完成的 Team 任务，请在任务结束后再删除。")

        execute(db, delete(Outbox).where(or_(
            (Outbox.aggregate_type == "team") & (Outbox.aggregate_id == team_id),
            Outbox.payload["team_id"].astext == str(team_id))))
        execute(db, delete(Item).where(Item.request_id.in_(select(Request.id).where(Request.team_id == team_id))))
        for relation in (TeamExecutionReceipt, Ownership, TeamAuthContext, TeamMember, TeamInvitation, Request):
            execute(db, delete(relation).where(relation.team_id == team_id))
        execute(db, delete(Workspace).where(Workspace.id == team_id))


def update_team_runtime(team_id, *, changes, manager_revision=None, conn=None):
    from core.storage.teams import repository as r

    allowed = {"last_sync_status", "permission_verified_at", "permissions", "role"}
    if set(changes) - allowed:
        raise ValueError("运行更新包含未授权字段")
    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if manager_revision is not None and team["manager_revision"] != int(manager_revision):
            return team
        if not changes:
            return team
        values = dict(changes)
        if "permissions" in values:
            values["permissions"] = Workspace.permissions.op("||")(json_value(json.loads(r._json(values["permissions"]))))
        return one(db, update(Workspace).where(Workspace.id == int(team_id)).values(
            **values, updated_at=func.now()).returning(*columns(Workspace)))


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
