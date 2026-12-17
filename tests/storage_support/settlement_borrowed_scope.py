"""借用结算事务的固定超时、保存点和锁观测；不向用例暴露数据库句柄。"""
from contextlib import contextmanager
from time import monotonic
from unittest.mock import patch
from psycopg import Cursor, Error  # noqa: F401
from psycopg.errors import QueryCanceled  # noqa: F401
from psycopg.pq import TransactionStatus
from core.storage import postgres
from core.storage.operations import common, permits, settlements
from tests.storage_support.isolation import require_isolated

IDLE, INTRANS = TransactionStatus.IDLE, TransactionStatus.INTRANS


class BorrowedProbe:
    def __init__(self, connection):
        self.__connection = connection

    @property
    def transaction_status(self):
        return self.__connection.info.transaction_status

    def set_scope_timeouts(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','2s',true), "
                        "set_config('lock_timeout','1500ms',true), txid_current()")
            return cur.fetchone()

    def after_scope_timeouts(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout'), "
                        "txid_current(), pg_sleep(.15)")
            return cur.fetchone()[:3]

    def isolate_tail(self, execution, *, deadline, entered=None):
        if entered is not None:
            entered.set()
        return settlements.account_tail_isolated(execution.settlement_ticket, domain=execution.settlement_domain,
            account_id=execution.claimed_run["account_id"], resource_family=execution.claimed_run["resource_family"],
            deadline=deadline, conn=self.__connection)

    def set_short_lock_timeout(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','2s',true), set_config('lock_timeout','20ms',true)")

    def set_strict_statement_timeout(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','20ms',true), set_config('lock_timeout','2s',true), txid_current()")
            return cur.fetchone()

    def timeouts(self, *, transaction=False):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout')"
                        + (", txid_current()" if transaction else ""))
            return cur.fetchone()

    def transaction_id(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT txid_current()")
            return cur.fetchone()[0]

    def scoped_transaction_id(self):
        with settlements._account_tail_cursor(self.__connection, borrowed=True, deadline=monotonic() + .5) as cur:
            cur.execute("SELECT txid_current()")
            return cur.fetchone()[0]

    def scoped_sleep(self, *, earlier_deadline=False):
        connection = postgres._DeadlineConnection(self.__connection, monotonic() + .05) if earlier_deadline else self.__connection
        with settlements._account_tail_cursor(connection, borrowed=True, deadline=monotonic() + .5) as cur:
            cur.execute("SELECT pg_sleep(.15)" if earlier_deadline else "SELECT pg_sleep(.08)")

    def combined_budget_configuration(self):
        with self.__connection.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','2s',true), "
                        "set_config('lock_timeout','100ms',true), txid_current()")
            original = cur.fetchone()
        execute, commands = Cursor.execute, []

        def measured(cursor, query, params=None, **kwargs):
            if "set_config(" in str(query):
                commands.append(str(query))
            return execute(cursor, query, params, **kwargs)

        with patch.object(Cursor, "execute", measured):
            with settlements._account_tail_cursor(
                    self.__connection, borrowed=True, deadline=monotonic() + .5) as cur:
                cur.execute("SELECT current_setting('statement_timeout')::interval, "
                            "current_setting('lock_timeout')::interval")
                active = cur.fetchone()
        return {"configuration_commands": len(commands),
                "active_statement_ms": active[0].total_seconds() * 1000,
                "active_lock_ms": active[1].total_seconds() * 1000,
                "restored": original == self.timeouts(transaction=True)}


@contextmanager
def borrowed_scope():
    require_isolated()
    with postgres.connect() as conn:
        yield BorrowedProbe(conn)


@contextmanager
def block_resources():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"LOCK TABLE {common._table('operation_resources')} IN ACCESS EXCLUSIVE MODE")
        class Blocker:
            def release(self):
                conn.rollback()
        yield Blocker()


def admission_lock_available():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
                    (f"operation-execution-admission:{permits._settlement_domain().permit_schema}",))
        return cur.fetchone()[0]


@contextmanager
def observe_borrowed_tail(entered):
    original = settlements.account_tail_isolated

    def observed(*args, **kwargs):
        if kwargs.get("conn") is not None:
            entered.set()
        return original(*args, **kwargs)

    with patch.object(settlements, "account_tail_isolated", observed):
        yield
