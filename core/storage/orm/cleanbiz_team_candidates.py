"""Team 候选账号范围的映射条件，保留未关联邮箱的全局唯一判定。"""
from sqlalchemy import Text, and_, cast, func, or_, select
from sqlalchemy.orm import aliased

from core.storage.orm.domain_commands import all_rows, one
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.team_entities import TeamOwnership as Ownership, TeamWorkspace as Workspace
from core.storage.orm.team_entities import TeamMember as Member, TeamInvitation as Invitation
from core.storage.orm.team_predicates import normalized


def _matches(model, email_column):
    duplicate = aliased(Account)
    unique = ~select(duplicate.id).where(duplicate.id != Account.id,
        normalized(duplicate.email) == normalized(Account.email)).correlate(Account).exists()
    return or_(model.account_id == Account.id, and_(model.account_id.is_(None),
        normalized(getattr(model, email_column)) == normalized(Account.email),
        func.btrim(Account.email) != "", unique))


def candidate_page(connection, query, *, page, page_size):
    conditions = []
    archived = query.get("archived", "0")
    if archived != "all":
        conditions.append(Account.archived == (archived == "only"))
    if query.get("scope", "unassigned") == "unassigned":
        conditions.extend((
            ~select(Ownership.account_id).where(Ownership.account_id == Account.id).exists(),
            ~select(Workspace.id).where(Workspace.manager_account_id == Account.id).exists(),
            ~select(Member.id).where(_matches(Member, "email"), Member.membership_state == "joined").exists(),
            ~select(Invitation.id).where(_matches(Invitation, "email_snapshot"), or_(Invitation.active,
                Invitation.seat_reserved, Invitation.invitation_state == "pending", Invitation.membership_state == "joined")).exists(),
        ))
    if query.get("q"):
        conditions.append(or_(Account.email.ilike(f"%{query['q']}%"), cast(Account.id, Text) == query["q"]))
    for field, column in (("has_access_token", "account_has_access_token"),
                          ("has_password", "account_has_password"), ("totp_enabled", "account_totp_enabled")):
        if field in query:
            conditions.append(func.coalesce(getattr(Account, column), False) == query[field])
    if query.get("email_status"):
        conditions.append(func.coalesce(Account.email_invalid, False) == (query["email_status"] == "invalid"))
    total = one(connection, select(func.count().label("total")).select_from(Account).where(*conditions))["total"]
    rows = all_rows(connection, select(Account.id).where(*conditions).order_by(Account.id.desc())
        .limit(page_size).offset((page - 1) * page_size))
    return [row["id"] for row in rows], total
