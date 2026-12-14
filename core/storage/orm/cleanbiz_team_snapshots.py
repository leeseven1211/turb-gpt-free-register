"""Team 完整快照中关联邀请、缺项计数及席位释放的映射集合命令。"""
from sqlalchemy import and_, any_, case, delete, func, or_, select, update
from sqlalchemy.orm import aliased

from core.storage.orm.domain_commands import all_rows, execute
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.orm.team_entities import TeamInvitation as Invitation, TeamMember as Member
from core.storage.orm.team_entities import TeamWorkspace as Workspace, TeamOwnership as Ownership
from core.storage.orm.team_predicates import normalized

_ACTIVE = ("queued", "running", "waiting", "cancelling", "settling", "stopping")


def project_members(db, team_id, confirmed, departed, at, sequence):
    present = aliased(Member)
    other = aliased(Account)
    joined = select(present.id).where(present.team_id == Invitation.team_id, present.membership_state == "joined",
        or_(present.account_id == Invitation.account_id, normalized(present.email) == normalized(Invitation.email_snapshot))).exists()
    duplicate = select(other.id).where(other.id != Account.id, normalized(other.email) == normalized(Member.email)).exists()
    conditions = (
        Invitation.team_id == int(team_id), ~Invitation.invite_only, Invitation.account_id == Member.account_id,
        Member.team_id == Invitation.team_id, Account.id == Member.account_id,
        or_(and_(Member.id == any_(confirmed), Member.membership_state == "joined", Member.last_verified_at == at,
            Member.source_revision == sequence), and_(Member.id == any_(departed), Member.membership_state == "left",
                Member.absent_complete_count >= 2, ~joined)),
        func.nullif(normalized(Member.email), "") == normalized(Invitation.email_snapshot),
        normalized(Account.email) == normalized(Member.email), ~duplicate,
        or_(Invitation.last_verified_at.is_(None), Invitation.last_verified_at <= at),
        or_(Invitation.membership_state != Member.membership_state, Member.membership_state == "left"),
    )
    status = case((and_(Member.membership_state == "left", Invitation.membership_state == "unconfirmed"),
        Invitation.membership_state), else_=Member.membership_state)
    return all_rows(db, update(Invitation).where(*conditions).values(membership_state=status, updated_at=func.now())
        .returning(Member.id, Member.membership_state))


def release_external(db, team_id, at):
    pending = aliased(Invitation)
    matching = (Member.team_id == Invitation.team_id, normalized(Member.email) == normalized(Invitation.email_snapshot))
    left = select(Member.id).where(*matching, Member.membership_state == "left", Member.absent_complete_count >= 2).exists()
    joined = select(Member.id).where(*matching, Member.membership_state == "joined").exists()
    waiting = select(pending.id).where(pending.team_id == Invitation.team_id,
        normalized(pending.email_snapshot) == normalized(Invitation.email_snapshot), pending.invitation_state == "pending").exists()
    execute(db, update(Invitation).where(Invitation.team_id == int(team_id), Invitation.invite_only,
        Invitation.membership_state == "joined", Invitation.invitation_state != "pending",
        or_(Invitation.last_verified_at.is_(None), Invitation.last_verified_at <= at), left, ~joined, ~waiting)
        .values(membership_state="left", seat_reserved=case((Invitation.execution_status.in_(_ACTIVE), Invitation.seat_reserved),
            else_=False), active=case((Invitation.execution_status.in_(_ACTIVE), Invitation.active), else_=False), updated_at=func.now()))


def release_absent(db, team_id):
    manager = select(Workspace.id).where(Workspace.id == Ownership.team_id,
        Workspace.manager_account_id == Ownership.account_id).exists()
    member = select(Member.id).where(Member.team_id == Ownership.team_id, Member.account_id == Ownership.account_id,
        Member.membership_state == "joined")
    invitation = select(Invitation.id).where(Invitation.team_id == Ownership.team_id,
        Invitation.account_id == Ownership.account_id)
    present = or_(manager, member.where(Member.absent_complete_count == 0).exists(),
        invitation.where(Invitation.invitation_state == "pending", Invitation.absent_complete_count == 0).exists())
    execute(db, update(Ownership).where(Ownership.team_id == int(team_id)).values(
        absent_complete_count=case((present, 0), else_=Ownership.absent_complete_count + 1), updated_at=func.now()))
    joined = select(Member.id).where(Member.team_id == Invitation.team_id, Member.membership_state == "joined", or_(
        and_(Invitation.account_id.is_not(None), Member.account_id == Invitation.account_id),
        and_(Invitation.email_snapshot.is_not(None), func.lower(func.btrim(Member.email)) == func.lower(func.btrim(Invitation.email_snapshot))))).exists()
    execute(db, update(Invitation).where(Invitation.team_id == int(team_id),
        or_(Invitation.absent_complete_count >= 2, Invitation.invitation_state.in_(("revoked", "expired"))),
        Invitation.invitation_state != "pending", Invitation.execution_status.not_in(_ACTIVE), ~joined)
        .values(seat_reserved=False, active=False, membership_state=case((Invitation.membership_state == "joined", "left"),
            else_=Invitation.membership_state), updated_at=func.now()))
    occupied = invitation.where(or_(Invitation.active, Invitation.invitation_state == "pending",
        Invitation.membership_state == "joined", Invitation.seat_reserved, Invitation.execution_status.in_(_ACTIVE))).exists()
    execute(db, delete(Ownership).where(Ownership.team_id == int(team_id), Ownership.absent_complete_count >= 2,
        ~manager, ~member.exists(), ~occupied))
