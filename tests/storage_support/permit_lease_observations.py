"""隔离库许可与租约测试的固定场景、行锁和独立版本观测。"""
from contextlib import contextmanager

from psycopg.types.json import Jsonb

from core.storage import postgres
from core.storage.operations import common, permits
from tests.storage_support.isolation import require_isolated


def seed_permits(count=1, *, run_id=None, remote=False):
    require_isolated()
    owner = {"host_id": "other-host"} if remote else permits.current_owner()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {postgres.qualified('operation_execution_permits')}
            (permit_id, execution_key, execution_id, run_id, task_type, owner)
            SELECT 'permit-' || n, 'key-' || n, 'generation-' || n, %s, 'synthetic', %s
            FROM generate_series(1, %s) n""", (run_id, Jsonb(owner), count))


def permit_versions():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT permit_id, xmin::text, verification_state, heartbeat_at, owner
            FROM {postgres.qualified('operation_execution_permits')} WHERE released_at IS NULL""")
        return {key: (version, state, heartbeat, owner) for key, version, state, heartbeat, owner in cur}


def replace_owner():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {postgres.qualified('operation_execution_permits')}
            SET owner=%s WHERE permit_id='permit-1'""", (Jsonb(permits.current_owner()),))


def admit_scopes():
    require_isolated()
    scopes = [{"kind": kind, "key": key, "limit": 2} for kind, key in (
        ("global", "all"), ("type", "synthetic"), ("batch", "batch-1"))]
    return permits.try_admit(
        execution_key="key-1", task_type="synthetic", execution_id="generation-1",
        run_id=None, batch_key="batch-1", owner=permits.current_owner(), metadata={},
        policy=lambda _: (scopes, 1, []), claim=lambda *_: {"id": 1},
    )


@contextmanager
def hold_lease(run_id):
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT run_id FROM {common._table('account_operation_leases')}
            WHERE run_id=%s FOR UPDATE""", (run_id,))
        assert cur.fetchone() == (run_id,)
        yield


@contextmanager
def fail_orphan_batch(run_id):
    """在包含指定执行的事务写完 Task、诊断和事件后模拟故障。"""
    from unittest.mock import patch
    from core.storage.operations import recovery, recovery_projection

    require_isolated()
    original = recovery_projection.project_orphaned_tasks_cur

    def project(cursor, recovered, ids):
        result = original(cursor, recovered, ids)
        if run_id in ids:
            raise RuntimeError("模拟恢复事务失败")
        return result

    with patch.object(recovery, "_ORPHAN_BATCH_SIZE", 2, create=True), \
            patch.object(recovery_projection, "project_orphaned_tasks_cur", project):
        yield


def interrupted_events():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT run_id FROM {common._table('operation_events')}
            WHERE event_type='run.interrupted' ORDER BY run_id""")
        return [row[0] for row in cur]


@contextmanager
def renew_after_selection(run):
    """候选读取后、受管目标取锁前，在另一事务完成真实续约。"""
    from unittest.mock import patch
    from core.storage.operations import recovery_runs, store

    require_isolated()
    original = recovery_runs.orphan_candidates

    def select_candidates(*args, **kwargs):
        selected = original(*args, **kwargs)
        assert run["id"] in [row["id"] for row in selected]
        token = store.acquire_account_lease(account_id=run["account_id"], run_id=run["id"],
                                             resource_family=run["resource_family"])
        assert token
        assert store.heartbeat_run(run["id"], token)
        assert store.release_account_lease(run["id"], token)
        return selected

    with patch.object(recovery_runs, "orphan_candidates", select_candidates):
        yield
