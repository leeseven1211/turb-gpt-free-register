"""ORM 借用单一 PostgreSQL 会话的真实事务契约。"""
import time
from unittest.mock import patch

from psycopg import errors
from psycopg.rows import dict_row
from sqlalchemy import select, text

from core.storage import postgres as pg, records
from core.storage.orm.session import orm_session
from tests.support_pg import PostgresTestCase


class ORMTransactionTests(PostgresTestCase):
    def setUp(self):
        records.init()

    def test_same_physical_session_dict_factory_and_external_transaction(self):
        with pg.connect(row_factory=dict_row) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_backend_pid() AS pid")
                pid = cur.fetchone()['pid']
                cur.execute("CREATE TEMP TABLE orm_transaction_fixture(value integer) ON COMMIT DROP")
                cur.execute("INSERT INTO orm_transaction_fixture VALUES (7)")
            with patch.object(pg, 'connect', side_effect=AssertionError('second checkout')):
                with orm_session(conn) as session:
                    self.assertEqual(pid, session.scalar(text('SELECT pg_backend_pid()')))
                    self.assertEqual(7, session.scalar(text('SELECT value FROM orm_transaction_fixture')))
            with conn.cursor() as cur:
                cur.execute('SELECT value FROM orm_transaction_fixture')
                self.assertEqual({'value': 7}, cur.fetchone())

    def test_external_rollback_and_savepoint_remain_owned_by_caller(self):
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute('CREATE TEMP TABLE orm_rollback_fixture(value integer) ON COMMIT DROP')
            try:
                with conn.transaction():
                    with orm_session(conn) as session:
                        session.execute(text('INSERT INTO orm_rollback_fixture VALUES (9)'))
                    raise ValueError('abort savepoint')
            except ValueError:
                pass
            with orm_session(conn) as session:
                self.assertEqual(0, session.scalar(text('SELECT count(*) FROM orm_rollback_fixture')))

    def test_driver_exception_class_and_outer_transaction_survive(self):
        with pg.connect() as conn:
            with self.assertRaises(errors.DivisionByZero):
                with conn.transaction():
                    with orm_session(conn) as session:
                        session.scalar(text('SELECT 1/0'))
            with conn.cursor() as cur:
                cur.execute('SELECT 3')
                self.assertEqual(3, cur.fetchone()[0])

    def test_deadline_cursor_is_not_unwrapped_and_next_borrow_is_clean(self):
        with self.assertRaises(errors.QueryCanceled):
            with pg.connect(deadline=time.monotonic() + .15) as conn:
                with orm_session(conn) as session:
                    session.scalar(text('SELECT pg_sleep(1)'))
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute("SHOW statement_timeout")
                self.assertEqual('0', cur.fetchone()[0])

    def test_deadline_is_reapplied_to_every_statement(self):
        with self.assertRaises(TimeoutError):
            with pg.connect(deadline=time.monotonic() + .3) as conn:
                with orm_session(conn) as session:
                    session.scalar(select(1))
                    time.sleep(.35)
                    session.scalar(select(2))

    def test_readonly_and_transaction_lock_share_the_callers_scope(self):
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute('SET TRANSACTION READ ONLY')
            with orm_session(conn) as session:
                self.assertEqual(1, session.scalar(select(1)))
        with pg.connect() as owner:
            with orm_session(owner) as session:
                session.execute(text('SELECT pg_advisory_xact_lock(81235)'))
            with self.assertRaises(errors.LockNotAvailable):
                with pg.connect() as contender:
                    with contender.cursor() as cur:
                        cur.execute("SET LOCAL lock_timeout='80ms'")
                        cur.execute('SELECT pg_advisory_xact_lock(81235)')
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute('SELECT pg_try_advisory_xact_lock(81235)')
                self.assertTrue(cur.fetchone()[0])

    def test_autocommit_connection_is_rejected_before_any_orm_query(self):
        with pg.connect() as conn:
            conn.autocommit = True
            try:
                with self.assertRaisesRegex(ValueError, 'autocommit'):
                    with orm_session(conn) as session:
                        session.scalar(select(1))
            finally:
                conn.autocommit = False

    def test_commit_is_rejected_and_scope_close_keeps_uncommitted_writes(self):
        with pg.connect() as conn:
            with conn.cursor() as cur:
                cur.execute('CREATE TEMP TABLE orm_commit_fixture(value integer) ON COMMIT DROP')
            with orm_session(conn) as session:
                session.execute(text('INSERT INTO orm_commit_fixture VALUES (2)'))
                with self.assertRaisesRegex(RuntimeError, '禁止提交'):
                    session.commit()
            with conn.cursor() as cur:
                cur.execute('SELECT count(*) FROM orm_commit_fixture')
                self.assertEqual(1, cur.fetchone()[0])
