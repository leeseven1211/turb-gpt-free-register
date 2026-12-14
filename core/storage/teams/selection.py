"""Team 固定名单的持锁读取和消费记录。"""
from __future__ import annotations

from contextlib import contextmanager

from psycopg.rows import dict_row

from sqlalchemy import any_, select
from core.storage.orm.domain_commands import all_rows
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage import records
from core.storage.operations import bulk_common
from core.storage.teams.reads import _rows, _table


def preflight_accounts(conn, ids):
    rows = all_rows(conn, select(Account.id, Account.email, Account.deactivated).where(Account.id == any_(ids)))
    return {int(row["id"]): row for row in rows}


def get_selection(conn, selection_id, *, for_update):
    with conn.cursor(row_factory=dict_row) as cur:
        table = bulk_common.table("operation_selections")
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"] is None:
            return None
        lock = " FOR UPDATE" if for_update else ""
        cur.execute(f"SELECT * FROM {table} WHERE id=%s{lock}", (selection_id,))
        return cur.fetchone()


def get_consuming_request(conn, selection_id):
    with conn.cursor(row_factory=dict_row) as cur:
        table = _table("team_join_requests")
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"] is None:
            return None
        cur.execute(f"SELECT id FROM {table} WHERE selection_id=%s", (selection_id,))
        return cur.fetchone()


def get_fixed_accounts(conn, selection_id):
    return _rows(conn, f"""
        SELECT target_id,display_snapshot FROM {bulk_common.table('operation_selection_targets')}
        WHERE selection_id=%s AND target_kind='account' ORDER BY ordinal
    """, (selection_id,))


@contextmanager
def read_scope():
    from core.storage.teams.work_unit import _scope
    with bulk_common.connect() as connection, _scope(connection, read_only=True) as capability:
        yield capability
