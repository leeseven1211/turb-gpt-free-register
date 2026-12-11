"""账号的 Team 归属、邀请和执行状态集合读取。"""
from __future__ import annotations

from datetime import datetime

from core.storage.teams.read_common import (
    _ACTIVE_SQL,
    _INVITATION_COLUMNS,
    _connection,
    _normalized_email,
    _rows,
    _table,
)


def _ids(values):
    """过滤超过 PostgreSQL bigint 范围的引用，不改变有效目标顺序。"""
    return list(dict.fromkeys(int(value) for value in values if 0 < int(value) < 2**63))


def _target_email_ctes():
    """只对目标邮箱做一次全局去重，未关联事实不会按目标窗口误判唯一。"""
    normalized = _normalized_email("original.email")
    return f"""
        target_emails AS MATERIALIZED (
            SELECT DISTINCT normalized_email FROM targets WHERE normalized_email<>''
        ), unique_accounts AS MATERIALIZED (
            SELECT {normalized} AS normalized_email,min(original.id) AS account_id
            FROM {_table('registered_accounts')} original
            JOIN target_emails e ON e.normalized_email={normalized}
            GROUP BY {normalized} HAVING count(*)=1
        )
    """


def get_account_states(team_id, account_ids, *, conn=None):
    """在一个集合查询中取得账号能力、全部本地归属与本 Team 执行。"""
    ids = _ids(account_ids)
    if not ids:
        return {}
    accounts = _table("registered_accounts")
    workspaces = _table("team_workspaces")
    members = _table("team_members")
    invitations = _table("team_invitations")
    owners = _table("team_account_ownership")
    invitation_columns = ",".join(
        "a.id AS account_id" if name == "account_id" else f"i.{name}"
        for name in _INVITATION_COLUMNS
    )
    unlinked_invitation_columns = ",".join(
        "u.account_id" if name == "account_id" else f"i.{name}"
        for name in _INVITATION_COLUMNS
    )
    statement = f"""
        WITH targets AS MATERIALIZED (
            SELECT a.id,a.email,a.archived,a.email_invalid,a.deactivated,a.account_status_text,
                   a.account_has_access_token AS has_access_token,
                   a.account_has_password AS has_password,a.account_totp_enabled AS totp_enabled,
                   {_normalized_email("a.email")} AS normalized_email
            FROM {accounts} a WHERE a.id=ANY(%s::bigint[])
        ), {_target_email_ctes()}, member_relations AS MATERIALIZED (
            SELECT a.id AS account_id,m.team_id FROM targets a
            JOIN {members} m ON m.account_id=a.id WHERE m.membership_state='joined'
            UNION ALL
            SELECT u.account_id,m.team_id FROM unique_accounts u
            JOIN {members} m ON m.account_id IS NULL
              AND {_normalized_email("m.email")}=u.normalized_email
            WHERE m.membership_state='joined'
        ), target_invitations AS MATERIALIZED (
            SELECT {invitation_columns} FROM targets a JOIN {invitations} i ON i.account_id=a.id
            UNION ALL
            SELECT {unlinked_invitation_columns} FROM unique_accounts u
            JOIN {invitations} i ON i.account_id IS NULL
              AND {_normalized_email("i.email_snapshot")}=u.normalized_email
        ), relations AS (
            SELECT o.account_id,o.team_id FROM {owners} o JOIN targets a ON a.id=o.account_id
            UNION
            SELECT w.manager_account_id,w.id FROM {workspaces} w JOIN targets a ON a.id=w.manager_account_id
            UNION
            SELECT account_id,team_id FROM member_relations
            UNION
            SELECT account_id,team_id FROM target_invitations i
            WHERE i.active OR i.seat_reserved OR i.invitation_state='pending' OR i.membership_state='joined'
        ), ownership AS (
            SELECT r.account_id,TRUE AS has_owner,
                   COALESCE(jsonb_agg(jsonb_build_object(
                       'id',w.id::text,'workspace_id',w.workspace_id,
                       'name',w.name,'display_name',w.display_name
                   ) ORDER BY w.id) FILTER (WHERE w.id<>%s),'[]'::jsonb) AS other_teams
            FROM relations r JOIN {workspaces} w ON w.id=r.team_id GROUP BY r.account_id
        ), joined AS (
            SELECT DISTINCT account_id FROM member_relations WHERE team_id=%s
        ), local_invitations AS MATERIALIZED (
            SELECT * FROM target_invitations WHERE team_id=%s
        ), latest AS (
            SELECT DISTINCT ON (account_id) * FROM local_invitations
            ORDER BY account_id,updated_at DESC,id DESC
        ), executing AS (
            SELECT DISTINCT ON (account_id) * FROM local_invitations
            WHERE active AND execution_status IN ({_ACTIVE_SQL})
            ORDER BY account_id,updated_at DESC,id DESC
        ), reservations AS (
            SELECT account_id,bool_or(seat_reserved) AS reservation_active,
              bool_or(seat_reserved OR invitation_state='pending' OR membership_state='joined') AS already_occupied
            FROM local_invitations GROUP BY account_id
        )
        SELECT a.id,a.email,a.archived,a.has_access_token,a.has_password,a.totp_enabled,
               CASE WHEN a.email_invalid THEN 'invalid' ELSE 'unmarked' END AS email_status,
               (a.deactivated OR a.account_status_text IN
                   ('deactivated','disabled','deleted','banned')) AS account_unavailable,
               CASE WHEN a.has_access_token OR a.has_password THEN 'available'
                    WHEN a.email_invalid THEN 'missing' ELSE 'unknown' END AS auth_capability,
               COALESCE(o.other_teams,'[]'::jsonb) AS other_teams,
               j.account_id IS NOT NULL AS already_member,
               CASE WHEN e.id IS NOT NULL THEN to_jsonb(e) ELSE NULL END AS active_invitation,
               CASE WHEN i.id IS NOT NULL THEN to_jsonb(i) ELSE NULL END AS invitation,
               COALESCE(s.reservation_active,FALSE) AS reservation_active,
               COALESCE(s.already_occupied,FALSE) AS already_occupied,
               COALESCE(o.has_owner,FALSE) AS has_owner
        FROM targets a LEFT JOIN ownership o ON o.account_id=a.id
        LEFT JOIN joined j ON j.account_id=a.id LEFT JOIN latest i ON i.account_id=a.id
        LEFT JOIN executing e ON e.account_id=a.id LEFT JOIN reservations s ON s.account_id=a.id
    """
    with _connection(conn) as db:
        rows = _rows(db, statement, (ids, int(team_id), int(team_id), int(team_id)))
        return {row["id"]: row for row in rows}


def get_account_memberships(account_ids, *, conn=None):
    """为普通账号读取补充已确认关系；旧部署尚无 Team 表时返回空映射。"""
    ids = _ids(account_ids)
    if not ids:
        return {}
    members, teams = _table("team_members"), _table("team_workspaces")
    with _connection(conn) as db:
        available = _rows(
            db, "SELECT to_regclass(%s) IS NOT NULL AND to_regclass(%s) IS NOT NULL AS ready",
            (members, teams),
        )[0]["ready"]
        if not available:
            return {}
        rows = _rows(
            db, f"""
                WITH targets AS MATERIALIZED (
                    SELECT a.id,{_normalized_email("a.email")} AS normalized_email
                    FROM {_table("registered_accounts")} a WHERE a.id=ANY(%s::bigint[])
                ), {_target_email_ctes()}, resolved_members AS (
                    SELECT a.id AS resolved_account_id,m.id,m.team_id,m.role,m.membership_state,m.last_verified_at
                    FROM targets a
                    JOIN {members} m ON m.account_id=a.id WHERE m.membership_state='joined'
                    UNION ALL
                    SELECT u.account_id AS resolved_account_id,m.id,m.team_id,m.role,m.membership_state,m.last_verified_at
                    FROM unique_accounts u
                    JOIN {members} m ON m.account_id IS NULL
                      AND {_normalized_email("m.email")}=u.normalized_email
                    WHERE m.membership_state='joined'
                )
                SELECT DISTINCT ON (m.resolved_account_id,m.team_id)
                       m.resolved_account_id AS account_id,m.team_id::text AS team_id,w.workspace_id,w.name,w.display_name,
                       m.role,m.membership_state,m.last_verified_at
                FROM resolved_members m JOIN {teams} w ON w.id=m.team_id
                ORDER BY m.resolved_account_id,m.team_id,m.last_verified_at DESC NULLS LAST,m.id DESC
            """, (ids,),
        )
        result = {}
        for row in rows:
            account_id = row.pop("account_id")
            stamp = row.get("last_verified_at")
            if isinstance(stamp, datetime):
                row["last_verified_at"] = stamp.isoformat()
            result.setdefault(account_id, []).append(row)
        return result
