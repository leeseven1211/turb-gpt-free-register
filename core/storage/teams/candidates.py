"""读取候选账号的窄字段与团队占用范围。"""
from __future__ import annotations

from sqlalchemy import any_, func, or_, select
from core.storage.orm.domain_commands import all_rows
from core.storage.orm.record_entities import AccountIdentity as Account


def account_refs(account_ids, *, conn):
    rows = all_rows(conn, select(Account.id, Account.email, Account.archived).where(Account.id == any_(list(map(int, account_ids)))))
    return {row["id"]: {"id": str(row["id"]), "email": row["email"], "archived": bool(row["archived"])} for row in rows}


def candidate_page(query, *, page, page_size, conn):
    from core.storage.orm.cleanbiz_team_candidates import candidate_page as read_page
    return read_page(conn, query, page=page, page_size=page_size)


def find_candidate_accounts(ids, emails, *, conn):
    return all_rows(conn, select(Account.id, Account.email).where(or_(Account.id == any_(ids),
        func.lower(func.btrim(func.coalesce(Account.email, ""))) == any_(emails))).order_by(Account.id))
