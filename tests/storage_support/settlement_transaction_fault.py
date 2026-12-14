"""测试数据库事务故障边界；只由固定领域故障夹具选择注入位置。"""
from __future__ import annotations
from contextlib import contextmanager


ROLLBACK_SQL = """DO $$ BEGIN
    RAISE EXCEPTION 'synthetic retryable transaction rollback' USING ERRCODE='40001';
END $$"""


class TransactionFault:
    """Fault only after matching SQL ran, or after its transaction committed."""

    def __init__(self, original, matches, *, rollbacks=0, ack_losses=0):
        self.original, self.matches = original, matches
        self.rollbacks, self.ack_losses = rollbacks, ack_losses
        self.events = []
        self.sqlstates = []

    @contextmanager
    def connect(self, *args, **kwargs):
        owner = self
        matched = False

        class Cursor:
            def __init__(self, cursor, connection):
                self.cursor = cursor
                self.connection = connection

            def __getattr__(self, name):
                return getattr(self.cursor, name)

            def __enter__(self):
                self.cursor.__enter__()
                return self

            def __exit__(self, *exc):
                return self.cursor.__exit__(*exc)

            def execute(self, sql, params=None, **options):
                nonlocal matched
                self.cursor.execute(sql, params, **options)
                if owner.matches(" ".join(str(sql).split()), params):
                    matched = True
                    owner.events.append("matched_sql")
                    if owner.rollbacks:
                        owner.rollbacks -= 1
                        owner.events.append("sql_rollback")
                        # Real PostgreSQL raises SerializationFailure inside
                        # this transaction, after the target DELETE/UPDATE.
                        try:
                            self.cursor.execute(ROLLBACK_SQL)
                        except Exception as exc:
                            owner.sqlstates.append(getattr(exc, "sqlstate", None))
                            raise
                return self

        class Connection:
            def __init__(self, connection):
                self.connection = connection

            def __getattr__(self, name):
                return getattr(self.connection, name)

            def cursor(self, *args, **kwargs):
                return Cursor(self.connection.cursor(*args, **kwargs), self)

        with self.original(*args, **kwargs) as connection:
            yield Connection(connection)
        if matched:
            owner.events.append("transaction_committed")
            if owner.ack_losses:
                owner.ack_losses -= 1
                owner.events.append("committed_ack_lost")
                from psycopg import OperationalError
                raise OperationalError("synthetic exact transaction ACK unavailable")
