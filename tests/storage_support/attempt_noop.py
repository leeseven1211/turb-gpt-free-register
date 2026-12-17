"""隔离库内核对注册 Attempt 的行版本和锁内写入次数。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from psycopg import Cursor
from psycopg.errors import UniqueViolation

from core.storage.operations import common, projection_orm as orm
from core.storage.operations.projection_registration_attempt import _upsert_attempt, _upsert_attempt_state
from core.storage.orm.operation_entities import RegistrationAttempt as Attempt
from tests.storage_support.isolation import require_isolated


def snapshot():
    require_isolated()
    with common._connect() as conn:
        return conn.execute(
            f"SELECT *, xmin::text AS version FROM {common._table('registration_attempts')} "
            "WHERE source_root_job_id=1"
        ).fetchone()


def project(job, account=None, *, abort=False):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        locked = orm.first(cur, Attempt, Attempt.source_root_job_id == 1, lock=True)
        queries = []
        execute = Cursor.execute

        def observed(cursor, query, *args, **kwargs):
            if "registration_attempts" in str(query):
                queries.append(str(query).split()[0].upper())
            return execute(cursor, query, *args, **kwargs)

        with patch.object(Cursor, "execute", observed):
            result = _upsert_attempt_state(cur, root_job_id=1, job=job, account=account, locked=locked)
        if abort:
            raise RuntimeError("模拟调用方回滚")
        return result, queries


def set_uncertain():
    require_isolated()
    with common._connect() as conn:
        conn.execute(
            f"UPDATE {common._table('registration_attempts')} SET target_status='request_unknown', "
            "remote_identity_state='confirmed', remote_account_state='request_unknown', "
            "checkpoint='account_request_started', data=data || '{\"other\":true}'::jsonb WHERE source_root_job_id=1"
        )


def concurrent_create(job, accounts):
    require_isolated()
    start = Barrier(len(accounts))

    def run(account):
        with common._connect() as conn, conn.cursor() as cur:
            start.wait(timeout=10)
            return _upsert_attempt(cur, root_job_id=1, job=job, account=account)

    with ThreadPoolExecutor(max_workers=len(accounts)) as pool:
        return list(pool.map(run, accounts))


def conflicting_uuid_rejected():
    require_isolated()
    with common._connect() as conn:
        conn.execute(
            f"INSERT INTO {common._table('registration_attempts')} (attempt_uuid, source_root_job_id) VALUES (%s, 2)",
            (common._uuid("attempt", 1),),
        )
    try:
        project({})
    except UniqueViolation:
        return True
    return False
