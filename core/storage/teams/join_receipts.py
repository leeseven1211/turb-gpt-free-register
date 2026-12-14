"""Team 加入执行与成员离开回执的持久化。"""
from __future__ import annotations

import json
from sqlalchemy import any_, case, func, insert, or_, select, update
from core.storage.orm.domain_commands import all_rows, columns, equal, execute, json_value, one
from core.storage.orm.team_predicates import identity, normalized
from core.storage.orm.team_entities import TeamExecutionReceipt as Receipt, TeamMember as Member, TeamInvitation as Invitation, TeamJoinRequest as Request, TeamJoinItem as Item


from core.storage.teams.join_invitations import _invitation, update_invitation
from core.storage.teams.join_members import (
    _account_by_email, _apply_member, _refresh_known_counts, _release_departed_ownership, _timestamp,
)


def apply_member_leave_receipt(team_id, member_id, *, account_id, remote_user_id, workspace_id,
                               checked_at, task_id, run_id, conn=None):
    """投影已确认的自退事实，并原子释放该成员已结束的本地占用。"""
    from core.storage.teams import repository as r

    at = _timestamp(checked_at)
    if at is None or at.tzinfo is None:
        raise ValueError("退出核验时间必须包含时区")
    account_id = int(account_id)
    with r._write_connection(conn) as db:
        r._lock_account(db, account_id)
        team = r._require_team(db, team_id, lock=True)
        if team["workspace_id"] != workspace_id:
            r._error("team_workspace_mismatch", "退出回执工作区不符")
        member = r.get_member(team_id, member_id, conn=db, for_update=True)
        if member is None:
            r._error("team_member_leave_member_missing", "退出成员记录不存在", status=404)
        if member["account_id"] != account_id or member["remote_user_id"] != remote_user_id:
            r._error("team_member_leave_target_changed", "退出成员的账号或远端身份已变化")
        email = str(member.get("email") or "").strip().casefold()
        match_email = bool(email and _account_by_email(db, email) == account_id)
        members = all_rows(db, select(*columns(Member)).where(Member.team_id == int(team_id),
            identity(Member, account_id, email, match_email)).order_by(Member.id).with_for_update())
        invitations = all_rows(db, select(*columns(Invitation)).where(Invitation.team_id == int(team_id),
            identity(Invitation, account_id, email, match_email, email_field="email_snapshot")).order_by(Invitation.id).with_for_update())
        newer_member = any(
            item["membership_state"] == "joined" and (
                (item["last_verified_at"] is not None and item["last_verified_at"] > at)
                or item["remote_user_id"] not in (None, remote_user_id)
            ) for item in members
        )
        newer_join = any(
            item["invitation_state"] == "accepted" and item["membership_state"] == "joined"
            and item["last_verified_at"] is not None and item["last_verified_at"] > at
            for item in invitations
        )
        if newer_member or newer_join:
            return {"member": member, "local_binding_released": False,
                    "reason_code": "team_member_leave_newer_evidence", "superseded": True}
        member_ids = [item["id"] for item in members]
        execute(db, update(Member).where(Member.team_id == int(team_id), Member.id == any_(member_ids),
            or_(Member.last_verified_at.is_(None), Member.last_verified_at <= at)).values(membership_state="left", last_verified_at=at,
                last_task_id=task_id, last_run_id=run_id, execution_status="success", updated_at=func.now()))
        for invitation in invitations:
            if invitation["last_verified_at"] is not None and invitation["last_verified_at"] > at:
                continue
            ongoing = (invitation["invitation_state"] == "pending"
                       or invitation["execution_status"] in r.ACTIVE_STATUSES)
            # 独立的待接受邀请、正在执行的加入任务保留原占用。已结束的旧执行围栏失效。
            one(db, update(Invitation).where(Invitation.id == invitation["id"], Invitation.team_id == int(team_id)).values(
                membership_state="left", last_verified_at=at, active=case((ongoing, Invitation.active), else_=False),
                seat_reserved=case((ongoing, Invitation.seat_reserved), else_=False),
                execution_fence=Invitation.execution_fence + (0 if ongoing else 1), updated_at=func.now()).returning(Invitation.id))
        invitation_active = one(db, select(Invitation.id).where(Invitation.team_id == int(team_id),
            identity(Invitation, account_id, email, match_email, email_field="email_snapshot"),
            or_(Invitation.active, Invitation.seat_reserved, Invitation.invitation_state == "pending", Invitation.membership_state == "joined",
                Invitation.execution_status == any_(list(r.ACTIVE_STATUSES)))).limit(1)) is not None
        is_manager = team["manager_account_id"] == account_id
        if not invitation_active and not is_manager:
            _release_departed_ownership(db, team_id, account_id, email, match_email)
        join_pending = one(db, select(Item.request_id).join(Request, Request.id == Item.request_id).where(
            Request.team_id == int(team_id), Request.created_at <= at, Request.status.in_(("preparing", "queued", "running", "waiting")),
            Item.acceptance_status == "pending", identity(Item, account_id, email, match_email, email_field="email_snapshot")).limit(1)) is not None
        _refresh_known_counts(db, team_id)
        reason = None
        if join_pending:
            reason = "team_member_leave_join_pending"
        if invitation_active:
            reason = "team_member_leave_invitation_active"
        if is_manager:
            reason = "team_member_leave_manager_changed"
        return {"member": r.get_member(team_id, member_id, conn=db),
                "local_binding_released": not invitation_active and not is_manager,
                "reason_code": reason, "superseded": False}


def save_execution_receipt(team_id, *, request_key, workspace_id, manager_account_id, manager_revision,
                           execution_fence, kind, facts, invitation_id=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if workspace_id != team["workspace_id"]:
            r._error("team_workspace_mismatch", "回执工作区不符")
        r.records.advisory_xact_lock(db, f"team-receipt:{r.postgres.schema_name()}:{request_key}")
        old = one(db, select(*columns(Receipt)).where(equal(Receipt.request_key, request_key)))
        if old is not None:
            if (old["team_id"], old["invitation_id"], old["workspace_id"], old["kind"],
                old["manager_account_id"], old["manager_revision"], old["execution_fence"]) != (
                int(team_id), invitation_id, workspace_id, kind,
                int(manager_account_id), int(manager_revision), int(execution_fence)
            ):
                r._error("idempotency_conflict", "远端回执键冲突")
            return old
        intent = _invitation(db, team_id, invitation_id, lock=True) if invitation_id is not None else None
        row = one(db, insert(Receipt).values(team_id=int(team_id), invitation_id=invitation_id, request_key=request_key,
            workspace_id=workspace_id, manager_account_id=int(manager_account_id), manager_revision=int(manager_revision),
            execution_fence=int(execution_fence), kind=kind, facts=json_value(json.loads(r._json(facts)))).returning(*columns(Receipt)))
        # 回执总保留。当前事实只接受相同执行围栏，管理配置版本变化不抹掉原动作成果。
        observed_at = _timestamp(facts.get("observed_at") or facts.get("last_verified_at"))
        newer_fact = intent is not None and observed_at is not None and intent["last_verified_at"] is not None and (
            observed_at < intent["last_verified_at"]
        )
        if (intent is not None and intent["execution_fence"] == int(execution_fence)
            and not newer_fact):
            changes = {key: facts[key] for key in ("remote_invitation_id", "invitation_state", "membership_state",
                                                   "local_saved", "last_verified_at") if key in facts}
            if (changes.get("membership_state") == "joined" and not intent["invite_only"]
                    and intent["account_id"] is not None and observed_at is not None):
                departed = one(db, select(Member.id).where(Member.team_id == int(team_id), equal(Member.account_id, intent["account_id"]),
                    Member.membership_state == "left", Member.last_verified_at > observed_at,
                    normalized(Member.email) == func.lower(func.btrim(func.coalesce(intent["email_snapshot"], "")))).limit(1))
                if departed:
                    changes.pop("membership_state")
                    changes.pop("last_verified_at", None)
            # 已确认加入不能被较弱的迟到结果降级。
            if intent["membership_state"] == "joined" and changes.get("membership_state") == "unconfirmed":
                changes.pop("membership_state")
            if changes:
                changes.setdefault("last_verified_at", observed_at or r._now())
                update_invitation(team_id, intent["id"], changes=changes, execution_fence=execution_fence, conn=db)
            if changes.get("membership_state") == "joined" and intent["account_id"] is not None:
                _apply_member(db, team_id, {
                    "remote_user_id": facts.get("remote_user_id"), "email": intent["email_snapshot"],
                    "account_id": intent["account_id"], "membership_state": "joined",
                    "role": facts.get("role", "member"), "execution_status": intent["execution_status"],
                }, at=observed_at or _timestamp(facts.get("last_verified_at")) or r._now(),
                    task_id=intent["last_task_id"], run_id=intent["last_run_id"])
            _refresh_known_counts(db, team_id)
        return row
