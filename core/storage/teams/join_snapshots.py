"""Team 完整和部分远端快照的仓储应用。"""
from __future__ import annotations

from core.storage.teams.join_invitations import _find_intent, update_invitation
from core.storage.teams.join_members import _account_by_email, _apply_member
from core.storage.teams.workspace_writes import UNSET


def apply_sync_snapshot(team_id, *, workspace_id, manager_account_id, manager_revision, members=None,
                        invitations=None, purchased_seats=UNSET, name=UNSET, members_complete=False,
                        invitations_complete=False, observed_at=None, snapshot_sequence=None,
                        task_id=None, run_id=None, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        if team["workspace_id"] != workspace_id:
            r._error("team_workspace_mismatch", "同步工作区不符")
        if int(manager_account_id) != team["manager_account_id"] or int(manager_revision) != team["manager_revision"]:
            return team
        at = observed_at or r._now()
        if isinstance(at, str):
            at = r.datetime.fromisoformat(at.replace("Z", "+00:00"))
        if (snapshot_sequence is not None and int(snapshot_sequence) <= team["snapshot_sequence"]) or (
            team["last_snapshot_at"] is not None and at < team["last_snapshot_at"]
        ):
            return team
        sequence = int(snapshot_sequence) if snapshot_sequence is not None else team["snapshot_sequence"] + 1
        seen_members, seen_invitations, confirmed_external_emails, confirmed_managed_members = [], [], [], []
        departed_managed_members = []
        if members is not None:
            for item in members:
                member = _apply_member(db, team_id, item, at=at, source_revision=sequence, task_id=task_id, run_id=run_id)
                seen_members.append(member["id"])
                if member["membership_state"] == "joined" and member["email"]:
                    confirmed_external_emails.append(member["email"].strip().casefold())
                    if (member["account_id"] is not None and member["last_verified_at"] == at
                            and member["source_revision"] == sequence
                            and str(item.get("email") or "").strip().casefold()
                            == member["email"].strip().casefold()
                            and (item.get("account_id") is None
                                 or item["account_id"] == member["account_id"])):
                        confirmed_managed_members.append(member["id"])
        if invitations is not None:
            for item in invitations:
                email = item.get("email_snapshot") or item.get("email")
                account_id = item.get("account_id") or _account_by_email(db, email)
                intent = _find_intent(db, team_id, account_id=account_id, email=email,
                                      remote_id=item.get("remote_invitation_id"))
                if intent is None:
                    key = f"account:{account_id}" if account_id is not None else (
                        f"email:{str(email).strip().casefold()}" if email else "remote:" + str(item["remote_invitation_id"]))
                    intent = r._one(db, f"""
                        INSERT INTO {r.table('team_invitations')}(team_id,target_key,account_id,email_snapshot,invite_only)
                        VALUES (%s,%s,%s,%s,%s) RETURNING *
                    """, (int(team_id), key, account_id, email, account_id is None))
                elif intent["account_id"] is None and account_id is not None and not intent["invite_only"]:
                    # 尚未关联的远端记录可按唯一邮箱关联；已有账号关联不随显示邮箱变化改换。
                    with db.cursor() as cur:
                        cur.execute(f"UPDATE {r.table('team_invitations')} SET account_id=%s WHERE id=%s",
                                    (account_id, intent["id"]))
                seen_invitations.append(intent["id"])
                with db.cursor() as cur:
                    cur.execute(f"UPDATE {r.table('team_invitations')} SET absent_complete_count=0 WHERE id=%s",
                                (intent["id"],))
                if intent["last_verified_at"] is not None and at < intent["last_verified_at"]:
                    continue
                update_invitation(team_id, intent["id"], changes={
                    "remote_invitation_id": item.get("remote_invitation_id") or intent["remote_invitation_id"],
                    "invitation_state": item.get("invitation_state", "pending"),
                    "membership_state": item.get("membership_state", intent["membership_state"]),
                    "last_verified_at": at,
                }, conn=db)
        if confirmed_external_emails:
            # 当前快照中的成员正证据足以确认加入；不完整名单只限制缺项推断。
            confirmed = r._all(db, f"""
                UPDATE {r.table('team_invitations')} SET invitation_state='accepted',
                  membership_state='joined',local_saved=TRUE,last_verified_at=%s,
                  absent_complete_count=0,updated_at=now()
                WHERE team_id=%s AND invite_only
                  AND lower(btrim(COALESCE(email_snapshot,'')))=ANY(%s::text[])
                  AND (last_verified_at IS NULL OR last_verified_at<=%s) RETURNING id
            """, (at, int(team_id), confirmed_external_emails, at))
            seen_invitations.extend(row["id"] for row in confirmed)
        # 首次完整缺项只增加证据；后续完整读取再次确认缺项，才消退当前关系。
        # 邀请缺项并不证明具体撤回原因，保留历史接受事实并将 pending 改为 unconfirmed。
        if members_complete and members is not None:
            with db.cursor(row_factory=r.dict_row) as cur:
                cur.execute(f"""
                    UPDATE {r.table('team_members')} SET
                      absent_complete_count=absent_complete_count+1,
                      membership_state=CASE WHEN absent_complete_count>=1 AND membership_state='joined'
                        THEN 'left' ELSE membership_state END,updated_at=now()
                    WHERE team_id=%s AND NOT (id=ANY(%s::bigint[]))
                      AND (last_verified_at IS NULL OR last_verified_at<=%s)
                    RETURNING id,membership_state,absent_complete_count
                """, (int(team_id), seen_members, at))
                departed_managed_members = [
                    row["id"] for row in cur.fetchall()
                    if row["membership_state"] == "left" and row["absent_complete_count"] >= 2
                ]
        if confirmed_managed_members or departed_managed_members:
            # 仅投影本次同身份成员事实；邀请回执、认证保存和执行结果仍分别保留。
            with db.cursor(row_factory=r.dict_row) as cur:
                cur.execute(f"""
                    UPDATE {r.table('team_invitations')} i SET membership_state=CASE
                      WHEN m.membership_state='left' AND i.membership_state='unconfirmed'
                        THEN i.membership_state ELSE m.membership_state END,updated_at=now()
                    FROM {r.table('team_members')} m
                    JOIN {r.table(r.records.ACCOUNTS.name)} a ON a.id=m.account_id
                    WHERE i.team_id=%s AND NOT i.invite_only AND i.account_id=m.account_id
                      AND m.team_id=i.team_id
                      AND ((m.id=ANY(%s::bigint[]) AND m.membership_state='joined'
                            AND m.last_verified_at=%s AND m.source_revision=%s)
                        OR (m.id=ANY(%s::bigint[]) AND m.membership_state='left'
                            AND m.absent_complete_count>=2
                            AND NOT EXISTS (
                              SELECT 1 FROM {r.table('team_members')} present
                              WHERE present.team_id=i.team_id AND present.membership_state='joined'
                                AND (present.account_id=i.account_id OR
                                  lower(btrim(COALESCE(present.email,'')))=lower(btrim(COALESCE(i.email_snapshot,''))))
                            )))
                      AND NULLIF(lower(btrim(COALESCE(m.email,''))),'')
                        =lower(btrim(COALESCE(i.email_snapshot,'')))
                      AND lower(btrim(COALESCE(a.email,'')))=lower(btrim(COALESCE(m.email,'')))
                      AND NOT EXISTS (
                        SELECT 1 FROM {r.table(r.records.ACCOUNTS.name)} other
                        WHERE other.id<>a.id
                          AND lower(btrim(COALESCE(other.email,'')))=lower(btrim(COALESCE(m.email,'')))
                      )
                      AND (i.last_verified_at IS NULL OR i.last_verified_at<=%s)
                      AND (i.membership_state<>m.membership_state OR m.membership_state='left')
                    RETURNING m.id,m.membership_state
                """, (int(team_id), confirmed_managed_members, at, sequence, departed_managed_members, at))
                departed = [row["id"] for row in cur.fetchall() if row["membership_state"] == "left"]
                if departed:
                    # 缺项确认使用独立成员事实时间，迟到核验不能复活已确认离开的关系。
                    cur.execute(f"UPDATE {r.table('team_members')} SET last_verified_at=%s "
                                "WHERE team_id=%s AND id=ANY(%s::bigint[])",
                                (at, int(team_id), departed))
        if invitations_complete and invitations is not None:
            with db.cursor() as cur:
                cur.execute(f"""
                    UPDATE {r.table('team_invitations')} SET absent_complete_count=0
                    WHERE team_id=%s AND id=ANY(%s::bigint[])
                """, (int(team_id), seen_invitations))
                cur.execute(f"""
                    UPDATE {r.table('team_invitations')} SET
                      absent_complete_count=absent_complete_count+1,
                      invitation_state=CASE WHEN absent_complete_count>=1 AND invitation_state='pending'
                        THEN 'unconfirmed' ELSE invitation_state END,updated_at=now()
                    WHERE team_id=%s AND NOT (id=ANY(%s::bigint[]))
                      AND (last_verified_at IS NULL OR last_verified_at<=%s)
                """, (int(team_id), seen_invitations, at))
        if members_complete and invitations_complete and members is not None and invitations is not None:
            _release_external_departed_members(db, team_id, at=at)
            _release_confirmed_absent(db, team_id)
        changes = {"members_complete": bool(members_complete), "invitations_complete": bool(invitations_complete),
                   "last_snapshot_at": at, "snapshot_sequence": sequence,
                   "last_sync_status": "success" if members_complete and invitations_complete else "partial_success"}
        if members is not None:
            changes["members_synced_at"] = at
        if invitations is not None:
            changes["invitations_synced_at"] = at
        if members_complete and invitations_complete:
            changes["last_synced_at"] = at
        if purchased_seats is not r.UNSET:
            changes["purchased_seats"] = purchased_seats
        if name is not r.UNSET:
            changes["name"] = name
        if members_complete:
            changes["confirmed_member_count"] = r._one(db, f"SELECT count(DISTINCT identity_key) AS count "
                f"FROM {r.table('team_members')} WHERE team_id=%s AND membership_state='joined'", (int(team_id),))["count"]
        if invitations_complete:
            changes["pending_invite_count"] = r._one(db, f"SELECT count(*) AS count "
                f"FROM {r.table('team_invitations')} WHERE team_id=%s AND invitation_state='pending'", (int(team_id),))["count"]
        fields, values = zip(*changes.items())
        return r._one(db, f"UPDATE {r.table('team_workspaces')} SET " + ",".join(f"{key}=%s" for key in fields) +
                      ",updated_at=now() WHERE id=%s RETURNING *", (*values, int(team_id)))


def _release_external_departed_members(db, team_id, *, at):
    """已接受的历史邀请不能覆盖成员名单连续完整缺项的离开事实。"""
    from core.storage.teams import repository as r

    with db.cursor() as cur:
        cur.execute(f"""
            UPDATE {r.table('team_invitations')} i SET membership_state='left',
              seat_reserved=CASE WHEN execution_status IN
                ('queued','running','waiting','cancelling','settling','stopping')
                THEN seat_reserved ELSE FALSE END,
              active=CASE WHEN execution_status IN
                ('queued','running','waiting','cancelling','settling','stopping')
                THEN active ELSE FALSE END,updated_at=now()
            WHERE i.team_id=%s AND i.invite_only AND i.membership_state='joined'
              AND i.invitation_state<>'pending'
              AND (i.last_verified_at IS NULL OR i.last_verified_at<=%s)
              AND EXISTS (
                SELECT 1 FROM {r.table('team_members')} m WHERE m.team_id=i.team_id
                  AND lower(btrim(COALESCE(m.email,'')))=lower(btrim(COALESCE(i.email_snapshot,'')))
                  AND m.membership_state='left' AND m.absent_complete_count>=2
              )
              AND NOT EXISTS (
                SELECT 1 FROM {r.table('team_members')} m WHERE m.team_id=i.team_id
                  AND lower(btrim(COALESCE(m.email,'')))=lower(btrim(COALESCE(i.email_snapshot,'')))
                  AND m.membership_state='joined'
              )
              AND NOT EXISTS (
                SELECT 1 FROM {r.table('team_invitations')} pending WHERE pending.team_id=i.team_id
                  AND lower(btrim(COALESCE(pending.email_snapshot,'')))=lower(btrim(COALESCE(i.email_snapshot,'')))
                  AND pending.invitation_state='pending'
              )
        """, (int(team_id), at))


def _release_confirmed_absent(db, team_id):
    """仅双完整缺项、执行已终态且无当前远端关系时释放意图名额与业务占用。"""
    from core.storage.teams import repository as r

    with db.cursor() as cur:
        cur.execute(f"""
            UPDATE {r.table('team_account_ownership')} o SET absent_complete_count=CASE
              WHEN EXISTS (SELECT 1 FROM {r.table('team_workspaces')} t
                    WHERE t.id=o.team_id AND t.manager_account_id=o.account_id)
                OR EXISTS (SELECT 1 FROM {r.table('team_members')} m
                    WHERE m.team_id=o.team_id AND m.account_id=o.account_id
                      AND m.membership_state='joined' AND m.absent_complete_count=0)
                OR EXISTS (SELECT 1 FROM {r.table('team_invitations')} i
                    WHERE i.team_id=o.team_id AND i.account_id=o.account_id
                      AND i.invitation_state='pending' AND i.absent_complete_count=0)
              THEN 0 ELSE absent_complete_count+1 END,updated_at=now()
            WHERE o.team_id=%s
        """, (int(team_id),))
        cur.execute(f"""
            UPDATE {r.table('team_invitations')} i SET seat_reserved=FALSE,active=FALSE,
              membership_state=CASE WHEN membership_state='joined' THEN 'left' ELSE membership_state END,updated_at=now()
            WHERE i.team_id=%s
              AND (i.absent_complete_count>=2 OR i.invitation_state IN ('revoked','expired'))
              AND i.invitation_state<>'pending'
              AND i.execution_status NOT IN ('queued','running','waiting','cancelling','settling','stopping')
              AND NOT EXISTS (
                SELECT 1 FROM {r.table('team_members')} m WHERE m.team_id=i.team_id AND m.membership_state='joined'
                  AND ((i.account_id IS NOT NULL AND m.account_id=i.account_id) OR
                       (i.email_snapshot IS NOT NULL AND lower(btrim(m.email))=lower(btrim(i.email_snapshot))))
              )
        """, (int(team_id),))
        cur.execute(f"""
            DELETE FROM {r.table('team_account_ownership')} o
            WHERE o.team_id=%s AND o.absent_complete_count>=2
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_workspaces')} t
                WHERE t.id=o.team_id AND t.manager_account_id=o.account_id)
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_members')} m
                WHERE m.team_id=o.team_id AND m.account_id=o.account_id AND m.membership_state='joined')
              AND NOT EXISTS (SELECT 1 FROM {r.table('team_invitations')} i
                WHERE i.team_id=o.team_id AND i.account_id=o.account_id AND
                  (i.active OR i.invitation_state='pending' OR i.membership_state='joined' OR i.seat_reserved OR
                   i.execution_status IN ('queued','running','waiting','cancelling','settling','stopping')))
        """, (int(team_id),))
