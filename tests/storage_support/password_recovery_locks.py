"""密码确认的 Attempt/Run 锁序夹具；线程和失败断言留在测试。"""
from contextlib import contextmanager
import threading

from psycopg.rows import dict_row

from core.storage import postgres
from tests.storage_support.isolation import require_isolated


class _AttemptLock:
    def __init__(self, cursor):
        self._cursor = cursor

    def wait_for_lock_contender(self):
        schema = require_isolated()
        with postgres.connect() as observer, observer.cursor() as cursor:
            for _ in range(100):
                cursor.execute(
                    "SELECT COUNT(*) FROM pg_stat_activity WHERE datname=current_database() "
                    "AND wait_event_type='Lock' AND (query LIKE %s OR query LIKE %s)",
                    (f'%"{schema}".%', f'%{schema}.%'),
                )
                if cursor.fetchone()[0]:
                    return True
                threading.Event().wait(0.01)
        return False

    def lock_account(self, account_id):
        self._cursor.execute(
            f"SELECT id FROM {postgres.qualified('registered_accounts')} WHERE id=%s FOR UPDATE",
            (account_id,),
        )


@contextmanager
def locked_attempt(attempt_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute("SET LOCAL lock_timeout='800ms'")
        cursor.execute(
            f"SELECT id FROM {postgres.qualified('registration_attempts')} WHERE id=%s FOR UPDATE", (attempt_id,),
        )
        yield _AttemptLock(cursor)


class _RunLock:
    def __init__(self, cursor):
        self._cursor = cursor

    def clear_attempt_execution(self, attempt_id):
        self._cursor.execute(
            f"UPDATE {postgres.qualified('registration_attempts')} SET active_execution_id=NULL WHERE id=%s",
            (attempt_id,),
        )


@contextmanager
def locked_registration_run(run_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT id FROM {postgres.qualified('registration_runs')} WHERE id=%s FOR UPDATE", (run_id,),
        )
        yield _RunLock(cursor)


def install_recovery_rejection():
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"CREATE FUNCTION {postgres.qualified('reject_recovery')}() RETURNS trigger "
            "LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION '测试事务回滚'; END $$"
        )
        cursor.execute(
            f"CREATE TRIGGER reject_recovery BEFORE UPDATE ON {postgres.qualified('account_password_recoveries')} "
            f"FOR EACH ROW EXECUTE FUNCTION {postgres.qualified('reject_recovery')}()"
        )
