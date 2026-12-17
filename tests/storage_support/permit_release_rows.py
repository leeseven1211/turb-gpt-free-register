"""精确许可归还的真实锁、提交屏障和容量断言，只在独立测试 schema 使用。"""
from contextlib import contextmanager
from threading import get_ident
from time import monotonic
from unittest.mock import patch

from psycopg import Connection
from sqlalchemy import func, insert, select

from core.storage import postgres
from core.storage.operations import permits
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit, ExecutionScope as Scope
from tests.storage_support.isolation import require_isolated


def initialize():
    require_isolated()
    permits.ensure_tables()


def seed_legacy(count=1):
    require_isolated()
    rows = [{"permit_id": f"row-{index}", "execution_key": f"release-lock:{index}",
             "execution_id": f"generation-{index}", "task_type": "plan_check", "owner": {},
             "metadata_payload": {}} for index in range(count)]
    with postgres.connect() as connection:
        entities.change(connection, insert(Permit).values(rows))
        entities.change(connection, insert(Scope).values([
            {"permit_id": row["permit_id"], "scope_kind": kind, "scope_key": key, "units": 1, "limit_snapshot": 50}
            for row in rows for kind, key in (("global", "deployment"), ("type", "plan_check"), ("batch", "release"))
        ]))
    return rows


def admit_legacy(key):
    require_isolated()
    return permits.try_admit(
        execution_key=key, task_type="plan_check", execution_id=key + "-generation", run_id=None, batch_key="release",
        owner={}, metadata={},
        policy=lambda connection: ([{"kind": kind, "key": value, "limit": 50}
            for kind, value in (("global", "deployment"), ("type", "plan_check"), ("batch", "release"))], 1, []),
        claim=lambda connection, execution_id: {"id": 0},
    )


@contextmanager
def admission_lock():
    require_isolated()
    with postgres.connect() as connection:
        permits.admission_lock(connection)
        yield


@contextmanager
def permit_share(permit_id):
    require_isolated()
    with postgres.connect() as connection:
        entities.first(connection, select(Permit.permit_id).where(
            Permit.permit_id == permit_id).with_for_update(read=True))
        yield


def active_facts():
    require_isolated()
    with postgres.connect() as connection:
        rows = entities.rows(connection, select(Permit.execution_key, func.count().label("n")).where(
            Permit.released_at.is_(None)).group_by(Permit.execution_key))
    return {"total": sum(row["n"] for row in rows), "max_per_key": max((row["n"] for row in rows), default=0)}


def release_before_commit(row, entered, resume):
    require_isolated()
    original, thread = Connection.commit, get_ident()

    def commit(connection):
        if get_ident() == thread:
            entered.set()
            if not resume.wait(3):
                raise AssertionError("未及时恢复许可归还提交")
        return original(connection)

    with patch.object(Connection, "commit", commit):
        return permits.release(row["permit_id"], row["execution_id"], deadline=monotonic() + 5)
