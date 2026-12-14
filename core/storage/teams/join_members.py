"""Team 加入、快照和回执共享的成员事实更新。"""
from __future__ import annotations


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
    members = r._all(db, f"""
        SELECT * FROM {r.table('team_members')} WHERE team_id=%s
          AND (account_id=%s OR (account_id IS NULL AND %s AND lower(btrim(COALESCE(email,'')))=%s))
    """, (int(team_id), account_id, match_email, email))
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
        saved = r._one(db, f"""
            UPDATE {r.table('team_invitations')} SET membership_state='left',active=FALSE,
              seat_reserved=FALSE,updated_at=now() WHERE team_id=%s AND id=%s RETURNING *
        """, (int(team_id), invitation["id"]))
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

    archived = r._one(db, f"SELECT id FROM {r.table(r.records.ACCOUNTS.name)} "
                         "WHERE id=%s AND archived FOR NO KEY UPDATE", (account_id,))
    if archived and not r.get_account_memberships([account_id], conn=db):
        r.records.patch_row(r.records.ACCOUNTS, account_id, {"archived": False, "archived_at": None}, conn=db)


def _apply_member(db, team_id, item, *, at, source_revision=0, task_id=None, run_id=None):
    from core.storage.teams import repository as r

    identity = _member_key(item)
    account_id = item.get("account_id")
    if account_id is None and item.get("email"):
        account_id = _account_by_email(db, item["email"])
    existing = r._one(db, f"SELECT * FROM {r.table('team_members')} WHERE team_id=%s AND "
                     "(identity_key=%s OR (remote_user_id IS NOT NULL AND remote_user_id=%s) "
                     "OR ((remote_user_id IS NULL OR %s::text IS NULL) AND account_id=%s)) ORDER BY id LIMIT 1 FOR UPDATE",
                     (int(team_id), identity, item.get("remote_user_id"), item.get("remote_user_id"), account_id))
    if existing is not None and existing["last_verified_at"] is not None and at < existing["last_verified_at"]:
        return existing
    # 远端身份已关联本地账号后，邮箱显示变化不改换关联。
    if existing and existing["account_id"] is not None:
        account_id = existing["account_id"]
    state = item.get("membership_state", "joined")
    already_linked = existing and existing["account_id"] is not None and existing["membership_state"] == "joined"
    if state == "joined" and account_id is not None and not already_linked:
        _clear_archive_on_first_membership(db, account_id)
    row = r._one(db, f"""
        INSERT INTO {r.table('team_members')}
          (team_id,identity_key,remote_user_id,email,account_id,role,membership_state,joined_at,
           last_verified_at,last_task_id,last_run_id,source_revision,execution_status)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT(team_id,identity_key) DO UPDATE SET
          remote_user_id=COALESCE(EXCLUDED.remote_user_id,{r.table('team_members')}.remote_user_id),
          email=COALESCE(EXCLUDED.email,{r.table('team_members')}.email),
          account_id=COALESCE({r.table('team_members')}.account_id,EXCLUDED.account_id),
          role=EXCLUDED.role,membership_state=EXCLUDED.membership_state,
          joined_at=COALESCE({r.table('team_members')}.joined_at,EXCLUDED.joined_at),
          last_verified_at=EXCLUDED.last_verified_at,last_task_id=COALESCE(EXCLUDED.last_task_id,{r.table('team_members')}.last_task_id),
          last_run_id=COALESCE(EXCLUDED.last_run_id,{r.table('team_members')}.last_run_id),
          source_revision=EXCLUDED.source_revision,absent_complete_count=0,
          execution_status=CASE WHEN EXCLUDED.last_task_id IS NULL THEN {r.table('team_members')}.execution_status
                                ELSE EXCLUDED.execution_status END,updated_at=now() RETURNING *
    """, (int(team_id), existing["identity_key"] if existing else identity, item.get("remote_user_id"),
          item.get("email"), account_id, item.get("role", "unknown"), state, item.get("joined_at"),
          at, task_id, run_id, int(source_revision), item.get("execution_status", "running" if task_id is not None else "none")))
    if state == "joined" and account_id is not None:
        # 历史多 Team 事实都保存；业务占用冲突不覆盖原 owner。
        r._one(db, f"""
            INSERT INTO {r.table('team_account_ownership')}(account_id,team_id,kind)
            VALUES (%s,%s,'member') ON CONFLICT(account_id) DO NOTHING RETURNING account_id
        """, (account_id, int(team_id)))
    return row


def _account_by_email(db, email):
    from core.storage.teams import repository as r

    if not email:
        return None
    accounts = r._all(db, f"SELECT id FROM {r.table(r.records.ACCOUNTS.name)} WHERE lower(btrim(COALESCE(email,'')))=%s LIMIT 2",
                      (str(email).strip().casefold(),))
    return accounts[0]["id"] if len(accounts) == 1 else None


def _timestamp(value):
    from core.storage.teams import repository as r

    return r.datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value


def _refresh_known_counts(db, team_id):
    """逐目标成果只更新已建立的计数，不虚构完整远端同步时间或未知数量。"""
    from core.storage.teams import repository as r

    with db.cursor() as cur:
        cur.execute(f"""
            UPDATE {r.table('team_workspaces')} w SET
              confirmed_member_count=CASE WHEN confirmed_member_count IS NULL THEN NULL ELSE (
                SELECT count(DISTINCT identity_key) FROM {r.table('team_members')}
                WHERE team_id=w.id AND membership_state='joined') END,
              pending_invite_count=CASE WHEN pending_invite_count IS NULL THEN NULL ELSE (
                SELECT count(*) FROM {r.table('team_invitations')}
                WHERE team_id=w.id AND invitation_state='pending') END,
              updated_at=now()
            WHERE w.id=%s
        """, (int(team_id),))
