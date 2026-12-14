"""Team 加入、快照和回执共享的成员事实更新。"""
from __future__ import annotations

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, one
from core.storage.orm.team_entities import TeamMember as Member, TeamInvitation as Invitation, TeamWorkspace as Workspace, TeamOwnership as Ownership
from core.storage.orm.record_entities import AccountIdentity as Account



def _release_departed_ownership(db, team_id, account_id, email, match_email):
    """仅释放目标 Team 已无当前成员或邀请占用的账号归属。"""
    from core.storage.teams import repository as r

    with db.cursor() as cur:
        cur.execute(f"""
            DELETE FROM {r.table('team_account_ownership')} ownership
            WHERE ownership.team_id=%s AND ownership.account_id=%s
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_workspaces')} workspace
                WHERE workspace.id=ownership.team_id AND workspace.manager_account_id=ownership.account_id)
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_members')} member
                WHERE member.team_id=ownership.team_id AND member.membership_state='joined'
                  AND (member.account_id=ownership.account_id OR (member.account_id IS NULL AND %s
                    AND lower(btrim(COALESCE(member.email,'')))=%s)))
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_invitations')} invitation
                WHERE invitation.team_id=ownership.team_id
                  AND (invitation.account_id=ownership.account_id OR (invitation.account_id IS NULL AND %s
                    AND lower(btrim(COALESCE(invitation.email_snapshot,'')))=%s))
                  AND (invitation.active OR invitation.seat_reserved OR invitation.invitation_state='pending'
                    OR invitation.membership_state='joined' OR invitation.execution_status=ANY(%s::text[])))
        """, (int(team_id), int(account_id), match_email, email, match_email, email, list(r.ACTIVE_STATUSES)))


def _settle_confirmed_member_departure(db, team_id, invitation):
    """旧加入父任务结束后收回退出时暂留的占位，保留原任务终态与邀请事实。"""
    from core.storage.teams import repository as r

    if invitation["invitation_state"] == "pending":
        return invitation
    email = str(invitation.get("email_snapshot") or "").strip().casefold()
    account_id = invitation["account_id"] or _account_by_email(db, email)
    match_email = bool(email and _account_by_email(db, email) == account_id)
    members = all_rows(db, select(*columns(Member)).where(Member.team_id == int(team_id), or_(
        equal(Member.account_id, account_id), Member.account_id.is_(None) & and_(match_email,
            func.lower(func.btrim(func.coalesce(Member.email, ""))) == email))))
    if any(member["membership_state"] == "joined" for member in members):
        return invitation
    team = r._require_team(db, team_id)
    for member in members:
        if member["membership_state"] != "left" or member["last_verified_at"] is None:
            continue
        if (invitation["last_verified_at"] is not None
                and invitation["last_verified_at"] > member["last_verified_at"]):
            continue
        receipt = r.find_member_remove_receipt(
            team_id, member["id"], account_id=member["account_id"],
            remote_user_id=member["remote_user_id"], workspace_id=team["workspace_id"], conn=db,
        )
        if receipt is None and account_id is not None:
            receipt = r.find_member_leave_receipt(
                team_id, member["id"], account_id=account_id,
                remote_user_id=member["remote_user_id"], workspace_id=team["workspace_id"], conn=db,
            )
        if receipt is None or _timestamp(receipt["facts"]["checked_at"]) > member["last_verified_at"]:
            continue
        saved = one(db, update(Invitation).where(Invitation.team_id == int(team_id), Invitation.id == invitation["id"]).values(
            membership_state="left", active=False, seat_reserved=False, updated_at=func.now()).returning(*columns(Invitation)))
        if account_id is not None:
            _release_departed_ownership(db, team_id, account_id, email, match_email)
        return saved
    return invitation


def _member_key(item):
    if item.get("remote_user_id"):
        return "remote:" + str(item["remote_user_id"])
    if item.get("email"):
        return "email:" + str(item["email"]).strip().casefold()
    if item.get("account_id"):
        return "account:" + str(item["account_id"])
    raise ValueError("成员缺少可识别身份")


def _clear_archive_on_first_membership(db, account_id):
    # 账号行锁与手动归档串行；跨 Team 的已有成员关系也算已归类。
    from core.storage.teams import repository as r

    archived = one(db, select(Account.id).where(equal(Account.id, account_id), Account.archived).with_for_update(key_share=True))
    if archived and not r.get_account_memberships([account_id], conn=db):
        r.records.patch_row(r.records.ACCOUNTS, account_id, {"archived": False, "archived_at": None}, conn=db)


def _apply_member(db, team_id, item, *, at, source_revision=0, task_id=None, run_id=None):
    from core.storage.teams import repository as r

    identity = _member_key(item)
    account_id = item.get("account_id")
    if account_id is None and item.get("email"):
        account_id = _account_by_email(db, item["email"])
    remote = item.get("remote_user_id")
    existing = one(db, select(*columns(Member)).where(Member.team_id == int(team_id), or_(
        equal(Member.identity_key, identity), Member.remote_user_id.is_not(None) & equal(Member.remote_user_id, remote),
        or_(Member.remote_user_id.is_(None), remote is None) & equal(Member.account_id, account_id)))
        .order_by(Member.id).limit(1).with_for_update())
    if existing is not None and existing["last_verified_at"] is not None and at < existing["last_verified_at"]:
        return existing
    # 远端身份已关联本地账号后，邮箱显示变化不改换关联。
    if existing and existing["account_id"] is not None:
        account_id = existing["account_id"]
    state = item.get("membership_state", "joined")
    already_linked = existing and existing["account_id"] is not None and existing["membership_state"] == "joined"
    if state == "joined" and account_id is not None and not already_linked:
        _clear_archive_on_first_membership(db, account_id)
    statement = insert(Member).values(team_id=int(team_id), identity_key=existing["identity_key"] if existing else identity,
        remote_user_id=item.get("remote_user_id"), email=item.get("email"), account_id=account_id, role=item.get("role", "unknown"),
        membership_state=state, joined_at=item.get("joined_at"), last_verified_at=at, last_task_id=task_id, last_run_id=run_id,
        source_revision=int(source_revision), execution_status=item.get("execution_status", "running" if task_id is not None else "none"))
    excluded = statement.excluded
    row = one(db, statement.on_conflict_do_update(index_elements=[Member.team_id, Member.identity_key], set_={
        "remote_user_id": func.coalesce(excluded.remote_user_id, Member.remote_user_id), "email": func.coalesce(excluded.email, Member.email),
        "account_id": func.coalesce(Member.account_id, excluded.account_id), "role": excluded.role,
        "membership_state": excluded.membership_state, "joined_at": func.coalesce(Member.joined_at, excluded.joined_at),
        "last_verified_at": excluded.last_verified_at, "last_task_id": func.coalesce(excluded.last_task_id, Member.last_task_id),
        "last_run_id": func.coalesce(excluded.last_run_id, Member.last_run_id), "source_revision": excluded.source_revision,
        "absent_complete_count": 0, "execution_status": case((excluded.last_task_id.is_(None), Member.execution_status), else_=excluded.execution_status),
        "updated_at": func.now(),
    }).returning(*columns(Member)))
    if state == "joined" and account_id is not None:
        one(db, insert(Ownership).values(account_id=account_id, team_id=int(team_id), kind="member")
            .on_conflict_do_nothing(index_elements=[Ownership.account_id]).returning(Ownership.account_id))
    return row


def _account_by_email(db, email):
    from core.storage.teams import repository as r

    if not email:
        return None
    accounts = all_rows(db, select(Account.id).where(func.lower(func.btrim(func.coalesce(Account.email, ""))) == str(email).strip().casefold()).limit(2))
    return accounts[0]["id"] if len(accounts) == 1 else None


def _timestamp(value):
    from core.storage.teams import repository as r

    return r.datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value


def _refresh_known_counts(db, team_id):
    """逐目标成果只更新已建立的计数，不虚构完整远端同步时间或未知数量。"""
    from core.storage.teams import repository as r

    members = select(func.count(Member.identity_key.distinct())).where(Member.team_id == Workspace.id,
        Member.membership_state == "joined").correlate(Workspace).scalar_subquery()
    invitations = select(func.count()).select_from(Invitation).where(Invitation.team_id == Workspace.id,
        Invitation.invitation_state == "pending").correlate(Workspace).scalar_subquery()
    execute(db, update(Workspace).where(Workspace.id == int(team_id)).values(
        confirmed_member_count=case((Workspace.confirmed_member_count.is_(None), None), else_=members),
        pending_invite_count=case((Workspace.pending_invite_count.is_(None), None), else_=invitations), updated_at=func.now()))
