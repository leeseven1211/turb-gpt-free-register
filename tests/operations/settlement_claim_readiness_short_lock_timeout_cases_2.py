"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from time import monotonic
from core.storage import postgres
from core.storage.operations import settlements


class BorrowedScopeCursorTestsPart1:
    def test_short_lock_timeout_does_not_shorten_unlocked_statement(self):
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','2s',true), "
                        "set_config('lock_timeout','20ms',true)")
            with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as scoped:
                scoped.execute("SELECT pg_sleep(.08)")
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout')")
            self.assertEqual(("2s", "20ms"), cur.fetchone())

    def test_idle_borrowed_connection_retains_callers_transaction(self):
        from psycopg.pq import TransactionStatus

        with postgres.connect() as conn:
            self.assertEqual(TransactionStatus.IDLE, conn.info.transaction_status)
            with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as cur:
                cur.execute("SELECT txid_current()")
                transaction_id = cur.fetchone()[0]
            self.assertEqual(TransactionStatus.INTRANS, conn.info.transaction_status)
            with conn.cursor() as cur:
                cur.execute("SELECT txid_current()")
                self.assertEqual(transaction_id, cur.fetchone()[0])

    def test_existing_statement_budget_remains_stricter_than_scope(self):
        from psycopg.errors import QueryCanceled

        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','20ms',true), "
                        "set_config('lock_timeout','2s',true), txid_current()")
            before = cur.fetchone()
            with self.assertRaises(QueryCanceled):
                with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as scoped:
                    scoped.execute("SELECT pg_sleep(.08)")
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout'), txid_current()")
            self.assertEqual(before, cur.fetchone())

    def test_existing_deadline_wrapper_retains_earlier_budget(self):
        from psycopg.errors import QueryCanceled

        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT txid_current()")
            transaction_id = cur.fetchone()[0]
            bounded = postgres._DeadlineConnection(conn, monotonic() + .05)
            with self.assertRaises(QueryCanceled):
                with settlements._account_tail_cursor(bounded, borrowed=True, deadline=monotonic() + .5) as scoped:
                    scoped.execute("SELECT pg_sleep(.15)")
            cur.execute("SELECT txid_current()")
            self.assertEqual(transaction_id, cur.fetchone()[0])
