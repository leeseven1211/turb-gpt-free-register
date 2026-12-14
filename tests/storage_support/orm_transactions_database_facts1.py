"""固定 SQL 场景，只回传已加载的观测值。"""

from unittest.mock import patch
from psycopg.rows import dict_row
from sqlalchemy import text
from core.storage import postgres as pg
from core.storage.orm.session import orm_session
from tests.storage_support.isolation import require_isolated


def same_physical_session_dict_factory_and_external_transaction_facts_1():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_backend_pid() AS pid")
            pid = cur.fetchone()["pid"]
            cur.execute("CREATE TEMP TABLE orm_transaction_fixture(value integer) ON COMMIT DROP")
            cur.execute("INSERT INTO orm_transaction_fixture VALUES (7)")
        with patch.object(pg, "connect", side_effect=AssertionError("second checkout")):
            with orm_session(conn) as session:
                observed_1 = pid
                observed_2 = session.scalar(text("SELECT pg_backend_pid()"))
                observed_3 = session.scalar(text("SELECT value FROM orm_transaction_fixture"))
        with conn.cursor() as cur:
            cur.execute("SELECT value FROM orm_transaction_fixture")
            observed_4 = cur.fetchone()
    return observed_1, observed_2, observed_3, observed_4


def external_rollback_and_savepoint_remain_owned_by_caller_facts_2():
    require_isolated()
    with pg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE TEMP TABLE orm_rollback_fixture(value integer) ON COMMIT DROP")
        try:
            with conn.transaction():
                with orm_session(conn) as session:
                    session.execute(text("INSERT INTO orm_rollback_fixture VALUES (9)"))
                raise ValueError("abort savepoint")
        except ValueError:
            pass
        with orm_session(conn) as session:
            observed_1 = session.scalar(text("SELECT count(*) FROM orm_rollback_fixture"))
    return observed_1


def deadline_cursor_is_not_unwrapped_and_next_borrow_is_clean_facts_3():
    require_isolated()
    with pg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SHOW statement_timeout")
            observed_1 = cur.fetchone()[0]
    return observed_1


def readonly_and_transaction_lock_share_the_callers_scope_facts_4():
    require_isolated()
    with pg.connect() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT pg_try_advisory_xact_lock(81235)")
            observed_1 = cur.fetchone()[0]
    return observed_1
