"""Team 邀请意图、容量读取和名额预留。"""
from __future__ import annotations

from core.storage.teams.join_members import _settle_confirmed_member_departure
from core.teams.domain import capacity as evaluate_capacity


def _invitation(db, team_id, invitation_id, *, lock=False):
    from core.storage.teams import repository as r

    row = r._one(db, f"SELECT * FROM {r.table('team_invitations')} WHERE team_id=%s AND id=%s" +
                 (" FOR UPDATE" if lock else ""), (int(team_id), int(invitation_id)))
    if row is None:
        r._error("invitation_not_found", "邀请不存在", status=404)
    return row


def _find_intent(db, team_id, *, account_id=None, email=None, remote_id=None):
    from core.storage.teams import repository as r

    conditions, values = [], [int(team_id)]
    if account_id is not None:
        conditions.append("account_id=%s")
        values.append(int(account_id))
    if email:
        conditions.append("lower(btrim(COALESCE(email_snapshot,'')))=%s")
        values.append(str(email).strip().casefold())
    if remote_id:
        conditions.append("remote_invitation_id=%s")
        values.append(remote_id)
    if not conditions:
        return None
    return r._one(db, f"SELECT * FROM {r.table('team_invitations')} WHERE team_id=%s AND ({' OR '.join(conditions)}) "
                  "ORDER BY (account_id IS NOT NULL) DESC,id LIMIT 1 FOR UPDATE", values)


def prepare_external_invitation(team_id, email, *, conn=None):
    """外部邮箱只保存邀请意图，不建立托管账号或账号业务占用。"""
    from core.storage.teams import repository as r

    normalized = str(email or "").strip().casefold()
    if not normalized:
        r._error("parameter_invalid", "邮箱不能为空", status=422)
    with r._write_connection(conn) as db:
        team = r._require_team(db, team_id, lock=True)
        managed = r._one(db, f"SELECT id FROM {r.table(r.records.ACCOUNTS.name)} "
                         "WHERE lower(btrim(COALESCE(email,'')))=%s LIMIT 1", (normalized,))
        if managed is not None:
            r._error("account_managed", "此邮箱已由本系统管理，请使用“加入账号”。", status=409)
        invitation = _find_intent(db, team_id, email=normalized)
        if invitation is not None:
            if not invitation["invite_only"]:
                r._error("account_managed", "此邮箱已有本系统账号的加入记录，请从“加入账号”继续。", status=409)
            return invitation
        return r._one(db, f"""
            INSERT INTO {r.table('team_invitations')}
              (team_id,target_key,email_snapshot,invite_only,manager_revision)
            VALUES (%s,%s,%s,TRUE,%s) RETURNING *
        """, (int(team_id), f"email:{normalized}", normalized, team["manager_revision"]))


def _occupancy_sql():
    # 已关联账号使用稳定本地 ID；未关联的相同邮箱也映射到此 ID，再对远端身份去重。
    from core.storage.teams import repository as r

    return f"""
        WITH raw_facts AS MATERIALIZED (
          SELECT m.account_id,lower(btrim(COALESCE(m.email,''))) AS email,m.identity_key AS identity
          FROM {r.table('team_members')} m
          WHERE m.team_id=%s AND m.membership_state='joined'
          UNION ALL
          SELECT i.account_id,lower(btrim(COALESCE(i.email_snapshot,''))),i.target_key
          FROM {r.table('team_invitations')} i
          WHERE i.team_id=%s AND (i.invitation_state='pending' OR i.seat_reserved OR i.membership_state='joined')
        ), target_emails AS (
          SELECT DISTINCT email FROM raw_facts WHERE account_id IS NULL AND email<>''
        ), identity_accounts AS MATERIALIZED (
          SELECT e.email,a.account_id FROM target_emails e LEFT JOIN LATERAL (
            SELECT min(matched.id) AS account_id FROM (
              SELECT id FROM {r.table(r.records.ACCOUNTS.name)}
              WHERE lower(btrim(COALESCE(email,'')))=e.email LIMIT 2
            ) matched HAVING count(*)=1
          ) a ON TRUE
        )
        SELECT count(DISTINCT COALESCE('account:'||COALESCE(f.account_id,a.account_id)::text,
          'email:'||NULLIF(f.email,''),f.identity)) AS occupied_count
        FROM raw_facts f LEFT JOIN identity_accounts a ON a.email=f.email
    """


def get_capacity(team_id, *, team=None, conn=None):
    """读取容量事实；调用方可复用同一只读事务已取得的 Team 窄快照。"""
    from core.storage.teams import repository as r

    if team is not None and int(team["id"]) != int(team_id):
        raise ValueError("Team 快照标识不符")
    with r._connection(conn) as db:
        if team is None:
            team = r._require_team(db, team_id)
        complete = team["members_complete"] and team["invitations_complete"]
        occupied = r._one(db, _occupancy_sql(), (int(team_id), int(team_id)))["occupied_count"] if complete else None
        facts = {key: team[key] for key in ("purchased_seats", "planned_member_limit",
                                          "members_complete", "invitations_complete")}
        facts["occupied_count"] = occupied
        return {**facts, **evaluate_capacity(facts, additional_required=None, eligible_count=1),
                "requires_sync": not complete}


def reserve_capacity(team_id, invitation_id, *, for_invite=True, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        # 受理时已取得跨 Team 账号占用；容量只在工作区锁内计算并预留。
        team = r._require_team(db, team_id, lock=True)
        invitation = _invitation(db, team_id, invitation_id, lock=True)
        capacity = get_capacity(team_id, conn=db)
        if invitation["account_id"] is not None and not invitation["invite_only"]:
            owner = r._one(db, f"SELECT team_id FROM {r.table('team_account_ownership')} WHERE account_id=%s",
                           (invitation["account_id"],))
            if owner is None or owner["team_id"] != int(team_id):
                return {"reserved": False, "reason_code": "already_in_another_team", "capacity": capacity}
        own_place = invitation["seat_reserved"] or invitation["invitation_state"] == "pending" or invitation["membership_state"] == "joined"
        if not for_invite:
            return {"reserved": True, "reason_code": None, "capacity": capacity}
        if capacity["effective_limit"] is None:
            return {"reserved": False, "reason_code": "team_limit_required", "capacity": capacity}
        if capacity["occupied_count"] is None:
            return {"reserved": False, "reason_code": "waiting_sync", "capacity": capacity}
        limit, occupied = capacity["effective_limit"], capacity["occupied_count"]
        if occupied > limit or (not own_place and occupied >= limit):
            return {"reserved": False, "reason_code": "waiting_capacity", "capacity": capacity}
        if not invitation["seat_reserved"]:
            update_invitation(team_id, invitation_id, changes={"seat_reserved": True}, conn=db)
        return {"reserved": True, "reason_code": None, "capacity": get_capacity(team_id, conn=db)}


def update_invitation(team_id, invitation_id, *, changes, execution_fence=None, conn=None):
    from core.storage.teams import repository as r

    allowed = {"remote_invitation_id", "invitation_state", "membership_state", "execution_status", "stage",
               "waiting_reason_code", "reason_code", "error_message", "last_task_id", "last_run_id", "active",
               "seat_reserved", "manager_revision", "local_saved", "last_verified_at"}
    if set(changes) - allowed:
        raise ValueError("邀请更新包含未授权字段")
    with r._write_connection(conn) as db:
        # 同步以 Team→成员→邀请的顺序写入，所有跨表执行投影沿用同一 Team 围栏。
        r._require_team(db, team_id, lock=True)
        old = _invitation(db, team_id, invitation_id, lock=True)
        if execution_fence is not None and int(execution_fence) != old["execution_fence"]:
            return old
        if not changes:
            return old
        fields, values = zip(*changes.items())
        row = r._one(db, f"UPDATE {r.table('team_invitations')} SET " +
                      ",".join(f"{field}=%s" for field in fields) +
                      ",updated_at=now() WHERE team_id=%s AND id=%s RETURNING *",
                      (*values, int(team_id), int(invitation_id)))
        if old["last_run_id"] is None and row["last_run_id"] is not None:
            # outbox 恢复首次创建执行时，把此前尚无引用的受理回执绑定到同一 Run。
            with db.cursor() as cur:
                cur.execute(f"""
                    UPDATE {r.table('team_join_request_items')} SET task_id=%s,run_id=%s,updated_at=now()
                    WHERE invitation_id=%s AND acceptance_status IN ('accepted','reused')
                      AND task_id IS NULL AND run_id IS NULL
                """, (row["last_task_id"], row["last_run_id"], int(invitation_id)))
        if set(changes) & {"execution_status", "reason_code", "error_message"}:
            # 请求回执跟随它实际引用的 Run；人工重跑的新 Run 不改写旧批次结果。
            with db.cursor() as cur:
                cur.execute(f"""
                    UPDATE {r.table('team_join_request_items')} SET execution_status=%s,
                      reason_code=%s,message=%s,updated_at=now()
                    WHERE invitation_id=%s AND acceptance_status IN ('accepted','reused')
                      AND task_id IS NOT DISTINCT FROM %s AND run_id IS NOT DISTINCT FROM %s
                """, (row["execution_status"], row["reason_code"], row["error_message"], int(invitation_id),
                      row["last_task_id"], row["last_run_id"]))
                if "execution_status" in changes:
                    cur.execute(f"""
                        UPDATE {r.table('team_members')} SET execution_status=%s,updated_at=now()
                        WHERE team_id=%s AND account_id=%s
                          AND last_task_id IS NOT DISTINCT FROM %s AND last_run_id IS NOT DISTINCT FROM %s
                    """, (row["execution_status"], int(team_id), row["account_id"],
                          row["last_task_id"], row["last_run_id"]))
        if "execution_status" in changes and row["execution_status"] not in r.ACTIVE_STATUSES:
            row = _settle_confirmed_member_departure(db, team_id, row)
        return row


def start_invitation_execution(team_id, invitation_id, *, task_id, run_id, conn=None):
    from core.storage.teams import repository as r

    with r._write_connection(conn) as db:
        r._require_team(db, team_id, lock=True)
        return r._one(db, f"""
            UPDATE {r.table('team_invitations')} SET execution_fence=execution_fence+1,
              last_task_id=%s,last_run_id=%s,execution_status='running',active=TRUE,updated_at=now()
            WHERE team_id=%s AND id=%s RETURNING *
        """, (int(task_id), int(run_id), int(team_id), int(invitation_id)))
