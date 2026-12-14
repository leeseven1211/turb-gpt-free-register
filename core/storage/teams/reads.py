# -*- coding: utf-8 -*-
"""Team、成员与邀请的窄字段列表和详情，以及原有读取入口。"""
from __future__ import annotations

from core.storage.teams.account_relationships import (
    get_account_memberships as get_account_memberships,
    get_account_states as get_account_states,
)
from core.storage.teams.member_actions import find_member_leave_receipt as find_member_leave_receipt
from core.storage.teams.read_common import (
    _ACTIVE_SQL,
    _INVITATION_COLUMNS,
    _connection,
    _normalized_email,
    _rows,
    _table,
)

_TEAM_COLUMNS = (
    "id", "workspace_id", "manager_account_id", "revision", "manager_revision",
    "name", "display_name", "role", "purchased_seats", "planned_member_limit",
    "confirmed_member_count", "pending_invite_count", "members_complete",
    "invitations_complete", "members_synced_at", "invitations_synced_at",
    "last_synced_at", "last_sync_status", "permission_verified_at", "permissions",
    "last_snapshot_at", "snapshot_sequence", "created_at", "updated_at",
)
_MEMBER_COLUMNS = (
    "id", "team_id", "identity_key", "remote_user_id", "email", "account_id",
    "role", "membership_state", "joined_at", "last_verified_at", "last_task_id",
    "last_run_id", "execution_status", "source_revision", "created_at", "updated_at",
)


def _columns(alias, names):
    return ",".join(f"{alias}.{name}" for name in names)


def _team_select(conn):
    from core.storage.operations import common as operation_common

    tasks = operation_common._table("operation_tasks")
    runs = operation_common._table("operation_runs")
    present = _rows(conn, "SELECT to_regclass(%s) IS NOT NULL "
                    "AND to_regclass(%s) IS NOT NULL AS ready", (tasks, runs))[0]["ready"]
    role_count = role_updated = ""
    role_join = ""
    if present:
        role_count = "+COALESCE(rp.processing_count,0)"
        role_updated = ",':',rp.processing_updated_at"
        role_join = (
            " LEFT JOIN LATERAL ("
            "SELECT count(*)::integer AS processing_count,"
            "max(COALESCE(r.heartbeat_at,r.created_at)) AS processing_updated_at "
            f"FROM {tasks} t JOIN {runs} r ON r.id=t.last_run_id "
            "WHERE t.team_id=w.id AND t.task_type IN ('team_member_roles','team_member_leave','team_member_remove') "
            "AND t.source_system='team_management' AND t.account_id IS NULL "
            f"AND r.status IN ({_ACTIVE_SQL})"
            ") rp ON TRUE"
        )
    return (
        f"SELECT {_columns('w', _TEAM_COLUMNS)},"
        "a.email AS manager_email,a.archived AS manager_archived,"
        f"(COALESCE(p.processing_count,0){role_count})::integer AS processing_count,"
        "md5(concat(w.id,':',w.updated_at,':',a.updated_at,':',"
        f"COALESCE(p.processing_count,0){role_count},':',p.processing_updated_at"
        f"{role_updated})) AS _read_revision_key "
        f"FROM {_table('team_workspaces')} w "
        f"LEFT JOIN {_table('registered_accounts')} a ON a.id=w.manager_account_id "
        "LEFT JOIN LATERAL ("
        "SELECT count(DISTINCT COALESCE(i.account_id::text,i.target_key)) AS processing_count,"
        "max(i.updated_at) AS processing_updated_at "
        f"FROM {_table('team_invitations')} i "
        f"WHERE i.team_id=w.id AND i.active AND i.execution_status IN ({_ACTIVE_SQL})"
        ") p ON TRUE" + role_join
    )


def _account_select(table, alias, columns):
    email_column = "email_snapshot" if table == "team_invitations" else "email"
    selected = ",".join(
        f"COALESCE({alias}.account_id,a.id) AS account_id" if name == "account_id" else f"{alias}.{name}"
        for name in columns
    )
    return (
        f"SELECT {selected},"
        "a.email AS account_email,a.archived AS account_archived,"
        f"md5(concat({alias}.id,':',{alias}.updated_at,':',a.id,':',a.updated_at)) AS _read_revision_key "
        f"FROM {_table(table)} {alias} "
        "LEFT JOIN LATERAL (SELECT min(matches.id) AS account_id FROM ("
        f"SELECT original.id FROM {_table('registered_accounts')} original "
        f"WHERE {alias}.account_id IS NULL AND {_normalized_email(f'{alias}.{email_column}')}<>'' "
        f"AND {_normalized_email('original.email')}={_normalized_email(f'{alias}.{email_column}')} "
        "LIMIT 2) matches HAVING count(*)=1) matched ON TRUE "
        f"LEFT JOIN {_table('registered_accounts')} a ON a.id=COALESCE({alias}.account_id,matched.account_id)"
    )


def _filter(query, alias, fields, *, scope=(), values=(), search_fields=()):
    conditions, params = list(scope), list(values)
    for field in fields:
        if query.get(field) is not None:
            conditions.append(f"{alias}.{field}=%s")
            params.append(query[field])
    search = str(query.get("q") or "").strip()
    if search and search_fields:
        # q 是普通子串，不把用户输入的百分号和下划线当作 SQL 通配符。
        pattern = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        conditions.append("(" + " OR ".join(f"{field} ILIKE %s" for field in search_fields) + ")")
        params.extend(pattern for _ in search_fields)
    return (" AND ".join(conditions) if conditions else "TRUE"), params


def _page(conn, select, where, values, query, *, order, facets):
    """一次读取真实 total、完整范围修订及当前页，空页也保留 total。"""
    page, size = int(query.get("page", 1)), int(query.get("page_size", 20))
    source = select + " WHERE " + where
    include_facets = bool(query.get("include_facets"))
    facet_columns = []
    for name in facets if include_facets else ():
        facet_columns.append(
            f"'{name}',(SELECT COALESCE(jsonb_agg(jsonb_build_object("
            "'value',g.value,'count',g.count) ORDER BY g.value),'[]'::jsonb) "
            f"FROM (SELECT {name}::text AS value,count(*) AS count "
            f"FROM filtered GROUP BY {name}) g)"
        )
    facet_select = ",jsonb_build_object(" + ",".join(facet_columns) + ") AS _facets" if include_facets else ""
    statement = (
        f"WITH filtered AS MATERIALIZED ({source}),summary AS ("
        "SELECT count(*) AS _total,"
        "concat(count(*),':',md5(COALESCE(string_agg(_read_revision_key,',' ORDER BY id),''))) AS _revision"
        f"{facet_select} FROM filtered) "
        "SELECT p.*,s._total,s._revision FROM summary s LEFT JOIN LATERAL ("
        f"SELECT * FROM filtered ORDER BY {order} LIMIT %s OFFSET %s"
        ") p ON TRUE"
    )
    if include_facets:
        statement = statement.replace("SELECT p.*,s._total,s._revision FROM summary",
                                      "SELECT p.*,s._total,s._revision,s._facets FROM summary")
    rows = _rows(conn, statement, [*values, size, (page - 1) * size])
    result = {
        "items": [{key: value for key, value in row.items()
                   if key not in {"_total", "_revision", "_facets", "linked", "_read_revision_key"}}
                  for row in rows if row.get("id") is not None],
        "total": int(rows[0]["_total"]), "page": page, "page_size": size,
        "revision": rows[0]["_revision"],
    }
    if include_facets:
        result["facets"] = rows[0]["_facets"]
    return result


def get_team(team_id, *, for_update=False, conn=None):
    with _connection(conn) as db:
        rows = _rows(
            db, _team_select(db) + " WHERE w.id=%s" + (" FOR UPDATE OF w" if for_update else ""),
            (int(team_id),),
        )
        if not rows:
            return None
        row = rows[0]
        row.pop("_read_revision_key", None)
        return row


def list_teams(query=None, *, conn=None):
    query = query or {}
    where, values = _filter(
        query, "w", ("manager_account_id", "role", "last_sync_status"),
        search_fields=("w.name", "w.display_name", "w.id::text", "a.email"),
    )
    with _connection(conn) as db:
        return _page(
            db, _team_select(db), where, values, query, order="id DESC",
            facets=("role", "last_sync_status"),
        )


def get_member(team_id, member_id, *, conn=None, for_update=False):
    """按 Team 与成员双重身份读取，写回调用可锁定原成员行。"""
    statement = _account_select("team_members", "m", _MEMBER_COLUMNS)
    statement += " WHERE m.team_id=%s AND m.id=%s"
    if for_update:
        statement += " FOR UPDATE OF m"
    with _connection(conn) as db:
        rows = _rows(db, statement, (int(team_id), int(member_id)))
        if not rows:
            return None
        row = rows[0]
        row.pop("_read_revision_key", None)
        return row


def list_members(team_id, query=None, *, conn=None):
    query = {"membership_state": "joined", **(query or {})}
    where, values = _filter(
        query, "m", ("membership_state", "role"),
        scope=("m.team_id=%s",), values=(int(team_id),),
        search_fields=("m.email", "m.id::text", "m.account_id::text", "a.email"),
    )
    linked = query.get("linked", "all")
    if linked in {"linked", "unlinked"}:
        where += " AND a.id IS " + ("NOT NULL" if linked == "linked" else "NULL")
    select = _account_select("team_members", "m", _MEMBER_COLUMNS).replace(
        " FROM ", ",CASE WHEN a.id IS NULL THEN 'unlinked' ELSE 'linked' END AS linked FROM ", 1,
    )
    with _connection(conn) as db:
        return _page(
            db, select, where, values, query, order="id",
            facets=("membership_state", "role", "linked"),
        )


def list_invitations(team_id, query=None, *, conn=None):
    query = query or {}
    where, values = _filter(
        query, "i", ("invitation_state", "membership_state", "execution_status", "stage"),
        scope=("i.team_id=%s",), values=(int(team_id),),
        search_fields=("i.email_snapshot", "i.id::text", "i.account_id::text", "a.email"),
    )
    if query.get("join_request_id") is not None:
        where += (
            f" AND EXISTS (SELECT 1 FROM {_table('team_join_request_items')} r "
            f"JOIN {_table('team_join_requests')} j ON j.id=r.request_id "
            "WHERE r.invitation_id=i.id AND j.team_id=i.team_id AND j.id=%s)"
        )
        values.append(int(query["join_request_id"]))
    with _connection(conn) as db:
        return _page(
            db, _account_select("team_invitations", "i", _INVITATION_COLUMNS),
            where, values, query, order="updated_at DESC,id DESC",
            facets=("invitation_state", "membership_state", "execution_status", "stage"),
        )


def get_invitation(team_id, invitation_id, *, conn=None):
    with _connection(conn) as db:
        rows = _rows(
            db, _account_select("team_invitations", "i", _INVITATION_COLUMNS) +
            " WHERE i.team_id=%s AND i.id=%s",
            (int(team_id), int(invitation_id)),
        )
        if not rows:
            return None
        row = rows[0]
        row.pop("_read_revision_key", None)
        return row
