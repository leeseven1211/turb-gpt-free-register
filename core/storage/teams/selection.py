"""Team 固定名单的持锁读取和消费记录。"""
from __future__ import annotations

from contextlib import contextmanager

from psycopg.rows import dict_row

from sqlalchemy import any_, literal_column, select
from core.storage.orm.domain_commands import all_rows, equal, one
from core.storage.orm.operation_bulk_models import OperationSelection, OperationSelectionTarget
from core.storage.orm.team_entities import TeamJoinRequest
from core.storage.orm.record_entities import AccountIdentity as Account
from core.storage.operations import bulk_common
from core.storage.teams.reads import _table


def preflight_accounts(conn, ids):
    rows = all_rows(conn, select(Account.id, Account.email, Account.deactivated).where(Account.id == any_(ids)))
    return {int(row["id"]): row for row in rows}


def get_selection(conn, selection_id, *, for_update):
    with conn.cursor(row_factory=dict_row) as cur:
        table = bulk_common.table("operation_selections")
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"] is None:
            return None
        # 兼容历史精简 schema：保留 SELECT *，由映射表控制 FROM/条件与锁。
        statement = select(OperationSelection).with_only_columns(literal_column("*")).where(equal(OperationSelection.id, selection_id))
        return one(conn, statement.with_for_update() if for_update else statement, schema=bulk_common.store._schema_name())


def get_consuming_request(conn, selection_id):
    with conn.cursor(row_factory=dict_row) as cur:
        table = _table("team_join_requests")
        cur.execute("SELECT to_regclass(%s) AS name", (table,))
        if cur.fetchone()["name"] is None:
            return None
        return one(conn, select(TeamJoinRequest.id).where(equal(TeamJoinRequest.selection_id, selection_id)))


def get_fixed_accounts(conn, selection_id):
    return all_rows(conn, select(OperationSelectionTarget.target_id, OperationSelectionTarget.display_snapshot).where(
        equal(OperationSelectionTarget.selection_id, selection_id), OperationSelectionTarget.target_kind == "account").order_by(OperationSelectionTarget.ordinal),
        schema=bulk_common.store._schema_name())


@contextmanager
def read_scope():
    from core.storage.teams.work_unit import _scope
    with bulk_common.connect() as connection, _scope(connection, read_only=True) as capability:
        yield capability
