"""账号尾项集合核验的真实查询次数、期限恢复和独立持久化断言。"""
from time import monotonic
from unittest.mock import patch

from psycopg import Cursor

from core.storage import postgres
from core.storage.operations import common, settlements
from tests.storage_support.isolation import require_isolated


def measure_batch(checks, domain, *, expire=False):
    require_isolated()
    count = 0
    execute = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        nonlocal count
        count += 1
        return execute(cursor, query, params, **kwargs)

    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT set_config('statement_timeout','8s',true), set_config('lock_timeout','4s',true)")
        cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout')")
        before = cur.fetchone()
        try:
            with patch.object(Cursor, "execute", measured):
                result = settlements.account_tails_isolated(
                    checks, domain=domain, conn=conn, deadline=monotonic() + (-1 if expire else 3),
                )
        except TimeoutError:
            result = "expired"
        cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout')")
        after = cur.fetchone()
    return {"result": result, "statements": count, "settings_restored": before == after}


def probe_invalid_job(checks, domain, ticket):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        try:
            cur.execute(f"""UPDATE {common._table('operation_settlement_cleanup')}
                SET attempts=2 WHERE permit_id=%s AND execution_id=%s AND action_kind='resource_release'""",
                (ticket["permit_id"], ticket["execution_id"]))
            assert cur.rowcount == 1
            return settlements.account_tails_isolated(checks, domain=domain, conn=conn, deadline=monotonic() + 3)
        finally:
            conn.rollback()
