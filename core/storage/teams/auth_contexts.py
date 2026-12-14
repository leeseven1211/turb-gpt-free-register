"""Team 工作区认证上下文存取。"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage.orm.session import orm_session
from core.storage.orm.domain_entities import TeamAuthContext, entity_dict


def put_auth_context(team_id, account_id, *, workspace_id, identity_ref, encrypted_context, verified_at=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id)
        if workspace_id != team["workspace_id"]:
            r._error("team_workspace_mismatch", "认证工作区不符")
        statement = insert(TeamAuthContext).values(
            team_id=int(team_id), account_id=int(account_id), workspace_id=workspace_id,
            identity_ref=identity_ref, encrypted_context=encrypted_context, verified_at=verified_at,
        )
        statement = statement.on_conflict_do_update(
            index_elements=[TeamAuthContext.account_id, TeamAuthContext.team_id],
            set_={"identity_ref": statement.excluded.identity_ref,
                  "encrypted_context": statement.excluded.encrypted_context,
                  "verified_at": statement.excluded.verified_at,
                  "revision": TeamAuthContext.revision + 1, "updated_at": func.now()},
        ).returning(TeamAuthContext)
        with orm_session(db) as session:
            return entity_dict(session.scalars(statement).one())


def get_auth_context(team_id, account_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        with orm_session(db) as session:
            row = session.scalars(select(TeamAuthContext).where(
                TeamAuthContext.team_id == int(team_id), TeamAuthContext.account_id == int(account_id))).first()
            return entity_dict(row) if row else None


def find_auth_context(account_id, workspace_id, *, conn=None):
    from core.storage.teams import repository as r

    with r._connection(conn) as db:
        with orm_session(db) as session:
            row = session.scalars(select(TeamAuthContext).where(
                TeamAuthContext.account_id == int(account_id), TeamAuthContext.workspace_id == workspace_id)).first()
            return entity_dict(row) if row else None
