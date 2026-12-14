"""管理母号移除成员后的本地关系投影和独立回执读取。"""
from __future__ import annotations

from datetime import datetime
from sqlalchemy import any_, case, func, literal, or_, select, update
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, one
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.team_entities import TeamExecutionReceipt as Receipt, TeamMember as Member, TeamInvitation as Invitation, TeamJoinItem as Item, TeamJoinRequest as Request
from core.storage.orm.team_predicates import identity


from core.storage.teams.join_members import (
    _account_by_email, _refresh_known_counts, _release_departed_ownership, _timestamp,
)
from core.storage.teams.read_common import _connection, _rows, _table


def find_member_remove_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id, conn=None):
    """只复用同一成员、关联账号及工作区的已核验管理移除回执。"""
    with _connection(conn) as db:
        rows = all_rows(db, select(*columns(Receipt)).where(Receipt.team_id == int(team_id), equal(Receipt.workspace_id, workspace_id),
            Receipt.kind == "member_remove", Receipt.facts["member_id"].astext == str(member_id), Receipt.facts.has_key("account_id"),
            Receipt.facts["account_id"].astext.is_not_distinct_from(str(int(account_id)) if account_id is not None else None),
            equal(Receipt.facts["remote_user_id"].astext, remote_user_id), Receipt.facts["verified"] == literal(True, type_=JSONB)).order_by(Receipt.id.desc()))
        for row in rows:
            try:
                checked = datetime.fromisoformat(str(row['facts'].get('checked_at')).replace('Z', '+00:00'))
            except (TypeError, ValueError):
                continue
            if checked.tzinfo is not None:
                return row
        return None


def _identity_clause(alias, *, email_column='email'):
    return (f"({alias}.account_id=%s OR ({alias}.account_id IS NULL AND %s "
            f"AND lower(btrim(COALESCE({alias}.{email_column},'')))=%s))")


def _state(db, team_id, member, account_id, at):
    """账号为空时按已核验邮箱匹配外部关系，不改写账号关联。"""
    from core.storage.teams import repository as r

    email = str(member.get('email') or '').strip().casefold()
    match_email = bool(email and _account_by_email(db, email) == account_id)
    values = (account_id, match_email, email)
    members = all_rows(db, select(*columns(Member)).where(Member.team_id == int(team_id), or_(Member.id == member["id"],
        identity(Member, account_id, email, match_email))).order_by(Member.id).with_for_update())
    invitations = all_rows(db, select(*columns(Invitation)).where(Invitation.team_id == int(team_id),
        identity(Invitation, account_id, email, match_email, email_field="email_snapshot")).order_by(Invitation.id).with_for_update())
    newer = any(item['membership_state'] == 'joined' and (
        (item['last_verified_at'] is not None and item['last_verified_at'] > at)
        or item['remote_user_id'] not in (None, member['remote_user_id'])
    ) for item in members) or any(
        item['invitation_state'] == 'accepted' and item['membership_state'] == 'joined'
        and item['last_verified_at'] is not None and item['last_verified_at'] > at
        for item in invitations
    )
    return email, match_email, values, members, invitations, newer


def _apply_departure(db, team_id, members, invitations, *, at, task_id, run_id):
    from core.storage.teams import repository as r

    execute(db, update(Member).where(Member.team_id == int(team_id), Member.id == any_([item["id"] for item in members]),
        or_(Member.last_verified_at.is_(None), Member.last_verified_at <= at)).values(membership_state="left", last_verified_at=at,
        last_task_id=task_id, last_run_id=run_id, execution_status="success", updated_at=func.now()))
    for invitation in invitations:
        if invitation['last_verified_at'] is not None and invitation['last_verified_at'] > at:
            continue
        ongoing = (invitation['invitation_state'] == 'pending'
                   or invitation['execution_status'] in r.ACTIVE_STATUSES)
        one(db, update(Invitation).where(Invitation.id == invitation["id"], Invitation.team_id == int(team_id)).values(
            membership_state="left", last_verified_at=at, active=case((ongoing, Invitation.active), else_=False),
            seat_reserved=case((ongoing, Invitation.seat_reserved), else_=False),
            execution_fence=Invitation.execution_fence + (0 if ongoing else 1), updated_at=func.now()).returning(Invitation.id))


def apply_member_remove_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id,
                                checked_at, task_id, run_id, conn=None):
    """投影已确认的母号移除；停用或未关联本地账号的目标同样适用。"""
    from core.storage.teams import repository as r

    at = _timestamp(checked_at)
    if at is None or at.tzinfo is None:
        raise ValueError('移除核验时间必须包含时区')
    account_id = int(account_id) if account_id is not None else None
    with r._write_connection(conn) as db:
        if account_id is not None:
            r._lock_account(db, account_id)
        team = r._require_team(db, team_id, lock=True)
        if team['workspace_id'] != workspace_id:
            r._error('team_workspace_mismatch', '移除回执工作区不符')
        member = r.get_member(team_id, member_id, conn=db, for_update=True)
        if member is None:
            r._error('team_member_remove_member_missing', '移除成员记录不存在', status=404)
        if member['account_id'] != account_id or member['remote_user_id'] != remote_user_id:
            r._error('team_member_remove_target_changed', '移除成员的账号或远端身份已变化')
        manager = one(db, select(Account.email).where(equal(Account.id, team['manager_account_id'])))
        manager_email = str((manager or {}).get('email') or '').strip().casefold()
        if (account_id == team['manager_account_id'] or manager_email
                and str(member.get('email') or '').strip().casefold() == manager_email):
            r._error('team_member_remove_manager', '请先更换管理母号，再移出原管理母号')
        email, match_email, values, members, invitations, newer = _state(db, team_id, member, account_id, at)
        if newer:
            return {'member': member, 'local_binding_released': False,
                    'reason_code': 'team_member_remove_newer_evidence', 'superseded': True}
        _apply_departure(db, team_id, members, invitations, at=at, task_id=task_id, run_id=run_id)
        invitation_active = one(db, select(Invitation.id).where(Invitation.team_id == int(team_id),
            identity(Invitation, account_id, email, match_email, email_field="email_snapshot"),
            or_(Invitation.active, Invitation.seat_reserved, Invitation.invitation_state == "pending", Invitation.membership_state == "joined",
                Invitation.execution_status == any_(list(r.ACTIVE_STATUSES)))).limit(1)) is not None
        if account_id is not None and not invitation_active:
            _release_departed_ownership(db, team_id, account_id, email, match_email)
        join_pending = one(db, select(Item.request_id).join(Request, Request.id == Item.request_id).where(
            Request.team_id == int(team_id), Request.created_at <= at, Request.status.in_(("preparing", "queued", "running", "waiting")),
            Item.acceptance_status == "pending", identity(Item, account_id, email, match_email, email_field="email_snapshot")).limit(1)) is not None
        _refresh_known_counts(db, team_id)
        reason = ('team_member_remove_invitation_active' if invitation_active else
                  'team_member_remove_join_pending' if join_pending else None)
        return {'member': r.get_member(team_id, member_id, conn=db),
                'local_binding_released': not invitation_active,
                'reason_code': reason, 'superseded': False}
