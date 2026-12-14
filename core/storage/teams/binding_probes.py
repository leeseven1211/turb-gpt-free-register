"""Team 绑定探测及工作区授权校验。"""
from __future__ import annotations

import json

from sqlalchemy import func, insert, select, update
from sqlalchemy.dialects.postgresql import JSONB

from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import TeamBindingProbe, entity_dict
from core.storage.orm.record_entities import AccountIdentity


def create_probe(*, manager_account_id, target_workspace_id=None, task_id=None, run_id=None,
                 task_factory=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        with orm_session(db) as session:
            account = session.scalar(select(AccountIdentity.id).where(AccountIdentity.id == int(manager_account_id)))
            if account is None:
                r._error("account_not_found", "母账号不存在", status=404)
            row = entity_dict(session.scalars(insert(TeamBindingProbe).values(
                manager_account_id=int(manager_account_id), target_workspace_id=target_workspace_id,
                task_id=task_id, run_id=run_id).returning(TeamBindingProbe)).one())
        if task_factory:
            refs, _ = r._task_and_outbox(db, "team_probe", "probe", row["id"],
                                       {"probe_id": row["id"], "manager_account_id": int(manager_account_id),
                                        "target_workspace_id": target_workspace_id}, task_factory=task_factory)
            with orm_session(db) as session:
                row = entity_dict(session.scalars(update(TeamBindingProbe).where(
                    TeamBindingProbe.id == row["id"]).values(task_id=refs.get("task_id"),
                    run_id=refs.get("run_id")).returning(TeamBindingProbe)).one())
        return row


def get_probe(probe_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        with orm_session(db) as session:
            row = session.execute(select(TeamBindingProbe, AccountIdentity.email, AccountIdentity.archived).join(
                AccountIdentity, AccountIdentity.id == TeamBindingProbe.manager_account_id).where(
                TeamBindingProbe.id == int(probe_id))).first()
            return {**entity_dict(row[0]), "manager_email": row[1], "manager_archived": row[2]} if row else None


def update_probe(probe_id, *, status, stage=None, workspaces=None, task_id=None, run_id=None,
                 error_info=None, expected_revision=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        with orm_session(db) as session:
            found = session.scalars(select(TeamBindingProbe).where(
                TeamBindingProbe.id == int(probe_id)).with_for_update()).first()
            row = entity_dict(found) if found else None
        if row is None:
            r._error("probe_not_found", "探测不存在", status=404)
        if expected_revision is not None and row["revision"] != int(expected_revision):
            r._error("probe_revision_conflict", "探测版本变化")
        completed = r._now() if status in {"success", "failed", "cancelled", "interrupted"} else None
        workspaces = workspaces if workspaces is not None else row["workspaces"]
        candidates = [item for item in workspaces if item.get("workspace_type") == "team" and item.get("can_manage") is True]
        suggested = candidates[0]["workspace_id"] if status == "success" and len(candidates) == 1 else None
        with orm_session(db) as session:
            return entity_dict(session.scalars(update(TeamBindingProbe).where(
                TeamBindingProbe.id == int(probe_id)).values(
                    status=status, stage=func.coalesce(stage, TeamBindingProbe.stage),
                    workspaces=json.loads(r._json(workspaces)), task_id=func.coalesce(task_id, TeamBindingProbe.task_id),
                    run_id=func.coalesce(run_id, TeamBindingProbe.run_id), error_info=json.loads(r._json(error_info)) if error_info is not None else JSONB.NULL,
                    suggested_workspace_id=suggested, completed_at=completed,
                    expires_at=completed + r.timedelta(minutes=10) if status == "success" else None,
                    revision=TeamBindingProbe.revision + 1, updated_at=func.now(),
                ).returning(TeamBindingProbe)).one())


def _validate_probe(db, *, probe_id, probe_revision, manager_account_id, workspace_id):
    from core.storage.teams import repository as r

    with orm_session(db) as session:
        found = session.scalars(select(TeamBindingProbe).where(
            TeamBindingProbe.id == int(probe_id)).with_for_update(read=True)).first()
        probe = entity_dict(found) if found else None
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
