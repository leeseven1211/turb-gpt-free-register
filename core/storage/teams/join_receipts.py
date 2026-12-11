"""Team 加入执行与成员离开回执的持久化。"""
from __future__ import annotations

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
        members = r._all(db, f"""
            SELECT * FROM {r.table('team_members')} WHERE team_id=%s
              AND (account_id=%s OR (account_id IS NULL AND %s AND lower(btrim(COALESCE(email,'')))=%s))
            ORDER BY id FOR UPDATE
        """, (int(team_id), account_id, match_email, email))
        invitations = r._all(db, f"""
            SELECT * FROM {r.table('team_invitations')} WHERE team_id=%s
              AND (account_id=%s OR (account_id IS NULL AND %s
                AND lower(btrim(COALESCE(email_snapshot,'')))=%s))
            ORDER BY id FOR UPDATE
        """, (int(team_id), account_id, match_email, email))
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
        with db.cursor() as cur:
            cur.execute(f"""
                UPDATE {r.table('team_members')} SET membership_state='left',last_verified_at=%s,
                  last_task_id=%s,last_run_id=%s,execution_status='success',updated_at=now()
                WHERE team_id=%s AND id=ANY(%s::bigint[])
                  AND (last_verified_at IS NULL OR last_verified_at<=%s)
            """, (at, task_id, run_id, int(team_id), member_ids, at))
        for invitation in invitations:
            if invitation["last_verified_at"] is not None and invitation["last_verified_at"] > at:
                continue
            ongoing = (invitation["invitation_state"] == "pending"
                       or invitation["execution_status"] in r.ACTIVE_STATUSES)
            # 独立的待接受邀请、正在执行的加入任务保留原占用。已结束的旧执行围栏失效。
            r._one(db, f"""
                UPDATE {r.table('team_invitations')} SET membership_state='left',last_verified_at=%s,
                  active=CASE WHEN %s THEN active ELSE FALSE END,
                  seat_reserved=CASE WHEN %s THEN seat_reserved ELSE FALSE END,
                  execution_fence=execution_fence+CASE WHEN %s THEN 0 ELSE 1 END,updated_at=now()
                WHERE id=%s AND team_id=%s RETURNING id
            """, (at, ongoing, ongoing, ongoing, invitation["id"], int(team_id)))
        invitation_active = r._one(db, f"""
            SELECT 1 FROM {r.table('team_invitations')} WHERE team_id=%s
              AND (account_id=%s OR (account_id IS NULL AND %s
                AND lower(btrim(COALESCE(email_snapshot,'')))=%s))
              AND (active OR seat_reserved OR invitation_state='pending' OR membership_state='joined'
                OR execution_status=ANY(%s::text[])) LIMIT 1
        """, (int(team_id), account_id, match_email, email, list(r.ACTIVE_STATUSES))) is not None
        is_manager = team["manager_account_id"] == account_id
        if not invitation_active and not is_manager:
            _release_departed_ownership(db, team_id, account_id, email, match_email)
        join_pending = r._one(db, f"""
            SELECT 1 FROM {r.table('team_join_request_items')} item
            JOIN {r.table('team_join_requests')} request ON request.id=item.request_id
            WHERE request.team_id=%s AND request.created_at<=%s
              AND request.status IN ('preparing','queued','running','waiting')
              AND item.acceptance_status='pending'
              AND (item.account_id=%s OR (item.account_id IS NULL AND %s
                AND lower(btrim(COALESCE(item.email_snapshot,'')))=%s)) LIMIT 1
        """, (int(team_id), at, account_id, match_email, email)) is not None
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
        old = r._one(db, f"SELECT * FROM {r.table('team_execution_receipts')} WHERE request_key=%s", (request_key,))
        if old is not None:
            if (old["team_id"], old["invitation_id"], old["workspace_id"], old["kind"],
                old["manager_account_id"], old["manager_revision"], old["execution_fence"]) != (
                int(team_id), invitation_id, workspace_id, kind,
                int(manager_account_id), int(manager_revision), int(execution_fence)
            ):
                r._error("idempotency_conflict", "远端回执键冲突")
            return old
        intent = _invitation(db, team_id, invitation_id, lock=True) if invitation_id is not None else None
        row = r._one(db, f"""
            INSERT INTO {r.table('team_execution_receipts')}
              (team_id,invitation_id,request_key,workspace_id,manager_account_id,manager_revision,execution_fence,kind,facts)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb) RETURNING *
        """, (int(team_id), invitation_id, request_key, workspace_id, int(manager_account_id),
              int(manager_revision), int(execution_fence), kind, r._json(facts)))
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
                departed = r._one(db, f"""
                    SELECT 1 FROM {r.table('team_members')} m
                    WHERE m.team_id=%s AND m.account_id=%s AND m.membership_state='left'
                      AND m.last_verified_at>%s
                      AND lower(btrim(COALESCE(m.email,'')))=lower(btrim(COALESCE(%s,'')))
                    LIMIT 1
                """, (int(team_id), intent["account_id"], observed_at, intent["email_snapshot"]))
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
