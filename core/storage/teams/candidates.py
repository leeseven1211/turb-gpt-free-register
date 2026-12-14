"""读取候选账号的窄字段与团队占用范围。"""
from __future__ import annotations

from sqlalchemy import any_, func, or_, select
from core.storage.orm.domain_commands import all_rows
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage import records
from core.storage.teams.reads import _rows, _table


def account_refs(account_ids, *, conn):
    rows = all_rows(conn, select(Account.id, Account.email, Account.archived).where(Account.id == any_(list(map(int, account_ids)))))
    return {row["id"]: {"id": str(row["id"]), "email": row["email"], "archived": bool(row["archived"])} for row in rows}


def _matches_account(alias, email_column):
    """只给尚未关联且邮箱全局唯一的远端事实补充读取关联。"""
    return (
        f"({alias}.account_id=a.id OR ({alias}.account_id IS NULL "
        f"AND lower(btrim(COALESCE({alias}.{email_column},'')))=lower(btrim(COALESCE(a.email,''))) "
        "AND btrim(a.email)<>'' "
        f"AND NOT EXISTS(SELECT 1 FROM {_table(records.ACCOUNTS.name)} duplicate "
        "WHERE duplicate.id<>a.id AND lower(btrim(COALESCE(duplicate.email,'')))="
        "lower(btrim(COALESCE(a.email,''))))))"
    )


def candidate_page(query, *, page, page_size, conn):
    where, params = [], []
    archived = query.get("archived", "0")
    if archived != "all":
        where.append("a.archived=%s")
        params.append(archived == "only")
    if query.get("scope", "unassigned") == "unassigned":
        where.extend([
            f"NOT EXISTS(SELECT 1 FROM {_table('team_account_ownership')} o WHERE o.account_id=a.id)",
            f"NOT EXISTS(SELECT 1 FROM {_table('team_workspaces')} t WHERE t.manager_account_id=a.id)",
            f"NOT EXISTS(SELECT 1 FROM {_table('team_members')} m WHERE {_matches_account('m', 'email')} AND m.membership_state='joined')",
            f"NOT EXISTS(SELECT 1 FROM {_table('team_invitations')} i WHERE {_matches_account('i', 'email_snapshot')} "
            "AND (i.active OR i.seat_reserved OR i.invitation_state='pending' OR i.membership_state='joined'))",
        ])
    if query.get("q"):
        where.append("(a.email ILIKE %s OR a.id::text=%s)")
        params.extend([f"%{query['q']}%", query["q"]])
    for field, column in (("has_access_token", "account_has_access_token"),
                          ("has_password", "account_has_password"), ("totp_enabled", "account_totp_enabled")):
        if field in query:
            where.append(f"COALESCE(a.{column},FALSE)=%s")
            params.append(query[field])
    if query.get("email_status"):
        where.append("COALESCE(a.email_invalid,FALSE)=%s")
        params.append(query["email_status"] == "invalid")
    predicate = " AND ".join(where) or "TRUE"
    total = _rows(conn, f"SELECT count(*) AS total FROM {_table(records.ACCOUNTS.name)} a WHERE {predicate}", params)[0]["total"]
    rows = _rows(conn, f"SELECT a.id FROM {_table(records.ACCOUNTS.name)} a WHERE {predicate} "
                       "ORDER BY a.id DESC LIMIT %s OFFSET %s", (*params, page_size, (page - 1) * page_size))
    return [row["id"] for row in rows], total


def find_candidate_accounts(ids, emails, *, conn):
    return all_rows(conn, select(Account.id, Account.email).where(or_(Account.id == any_(ids),
        func.lower(func.btrim(func.coalesce(Account.email, ""))) == any_(emails))).order_by(Account.id))
