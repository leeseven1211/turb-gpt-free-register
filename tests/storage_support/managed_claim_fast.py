"""受管认领的隔离建数、指令计量和已提交链事实断言。"""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from threading import get_ident
from unittest.mock import patch
from uuid import uuid4

from psycopg import Cursor

from core.bulk_operations import adapters
from core.storage.operations import bulk, store
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from tests.storage_support import bulk_control_snapshots, bulk_lifecycle_facts, bulk_record_facts
from tests.storage_support.isolation import require_isolated


def prepare(account_ids):
    require_isolated()
    bulk_lifecycle_facts.reset_bulk_readiness()
    bulk_lifecycle_facts.initialize_bulk_store()
    for account in account_ids:
        bulk_record_facts.update_account(account, {"status": "success", "access_token": "isolated-managed-claim"})
    with patch("core.bulk_operations.catalog.capture_settings", return_value={
        "config_revision": "managed-claim", "effective_settings": {},
    }):
        selection = bulk.create_selection(
            request_key=uuid4().hex, source={"kind": "ids", "ids": account_ids}, operation_key="plan_check",
            parameters={}, config_revision="managed-claim", config_snapshot={"config_snapshot_revision": 1},
        )
        freeze_account_selection(selection["id"])
        batch = bulk.create_batch(
            request_key=uuid4().hex, selection_id=selection["id"], selection_revision=1,
            operation_key="plan_check", parameters={}, config_revision="managed-claim", max_concurrency=50,
        )
    bulk.process_batch(batch["id"], adapters.submit_chunk)
    runs = bulk_control_snapshots.runs_batch_id(batch["id"])
    return batch["id"], [store.get_run(row["id"]) for row in runs]


@contextmanager
def count_statements():
    require_isolated()
    result = {"statements": 0, "queries": []}
    original = Cursor.execute
    owner = get_ident()

    def observed(cursor, query, params=None, **kwargs):
        if get_ident() == owner:
            result["statements"] += 1
            result["queries"].append(str(query)[:160])
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", observed):
        yield result


def ready_cursor():
    """热路径计量沿用初始化已建立的公平游标，不混入截表后的历史修复。"""
    require_isolated()
    from sqlalchemy.dialects.postgresql import insert
    from core.storage.orm import runtime_access as entities
    from core.storage.orm.execution_entities import ExecutionDispatchCursor as Cursor

    with store._connect() as conn:
        entities.change(conn, insert(Cursor).values(id=1).on_conflict_do_nothing())


def chain_facts(batch_id):
    require_isolated()
    rows = bulk_control_snapshots.batch_target_rounds_batch_id(batch_id)
    outbox = bulk_control_snapshots.projection_outbox_all()
    return {"states": [row["chain_state"] for row in rows],
            "started": [row["chain_started_at"] is not None for row in rows],
            "closed": [row["chain_closed_at"] is not None for row in rows],
            "revisions": [row["source_revision"] for row in rows],
            "events": sum(row["consumer_kind"] == "bulk_target" for row in outbox)}


def write_facts(batch_id, run_id):
    require_isolated()
    with store._connect() as conn:
        run = conn.execute(f"SELECT status,execution_id FROM {store._table('operation_runs')} WHERE id=%s",
                           (run_id,)).fetchone()
        task = conn.execute(f"SELECT status FROM {store._table('operation_tasks')} WHERE last_run_id=%s",
                            (run_id,)).fetchone()
        events = conn.execute(f"SELECT count(*) AS n FROM {store._table('operation_events')} "
                              "WHERE run_id=%s AND event_type='run.running'", (run_id,)).fetchone()["n"]
    return {"run": dict(run), "task": dict(task), "events": events, "chain": chain_facts(batch_id)}


@contextmanager
def prevent_claim_write(table):
    """在真实写入阶段抑制一行，验证 RETURNING 依赖不会发布半次认领。"""
    require_isolated()
    if table not in {"operation_tasks", "operation_events", "operation_batch_target_rounds"}:
        raise ValueError(table)
    with store._connect() as conn:
        conn.execute(f"CREATE FUNCTION {store._table('test_skip_claim_write')}() RETURNS trigger "
                     "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'")
        action = "INSERT" if table == "operation_events" else "UPDATE"
        conn.execute(f"CREATE TRIGGER test_skip_claim_write BEFORE {action} ON {store._table(table)} "
                     f"FOR EACH ROW EXECUTE FUNCTION {store._table('test_skip_claim_write')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_skip_claim_write ON {store._table(table)}")
            conn.execute(f"DROP FUNCTION {store._table('test_skip_claim_write')}()")


def occupy_account(run):
    require_isolated()
    from datetime import timedelta
    from sqlalchemy import func, insert
    from core.storage.orm import runtime_access as entities
    from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease

    task = store.create_runtime_task(task_type="plan_check", account_id=run["account_id"],
        email="managed-lease-conflict@example.test", trigger="test", resource_family="isolated-lease-owner")
    with store._connect() as conn:
        entities.change(conn, insert(Lease).values(account_id=run["account_id"], resource_family=run["resource_family"],
            run_id=task["run"]["id"], lease_token=uuid4().hex, expires_at=func.now() + timedelta(minutes=5)))


def set_admission_state(batch_id, state):
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"UPDATE {store._table('operation_batch_target_rounds')} SET admission_state=%s WHERE batch_id=%s",
                     (state, batch_id))


def seed_next_outbox(batch_id):
    require_isolated()
    with store._connect() as conn:
        target = conn.execute(f"SELECT id,source_revision FROM {store._table('operation_batch_target_rounds')} "
                              "WHERE batch_id=%s", (batch_id,)).fetchone()
        revision = target["source_revision"] + 1
        conn.execute(f"INSERT INTO {store._table('operation_projection_outbox')} "
            "(event_key,consumer_kind,target_round_id,source_kind,source_id,source_revision,event_kind) "
            "VALUES (%s,'bulk_target',%s,'target_round',%s,%s,'fact_changed')",
            (f"bulk_target:target_round:{target['id']}:{revision}:fact_changed",
             target["id"], target["id"], revision))


def claim_without_control(batch_id, run_id):
    """仅在回滚的隔离事务内构造缺失控制行，核验不能退回普通认领。"""
    require_isolated()
    from core.storage.operations.bulk_common import BulkError

    with store._connect() as conn:
        try:
            for name in ("operation_batch_rounds", "operation_batch_target_rounds", "operation_batch_control_commands"):
                conn.execute(f"ALTER TABLE {store._table(name)} DROP CONSTRAINT {name}_batch_id_fkey")
            conn.execute(f"DELETE FROM {store._table('operation_batch_controls')} WHERE batch_id=%s", (batch_id,))
            try:
                store.claim_run(run_id, execution_id=uuid4().hex, worker_pid=99, conn=conn)
            except BulkError as exc:
                return exc.code
            return None
        finally:
            conn.rollback()


def claim_in_rollback(run_id):
    """直接核验存储认领边界，不给未执行业务的断言创建结算义务。"""
    require_isolated()
    with store._connect() as conn:
        try:
            return store.claim_run(run_id, execution_id=uuid4().hex, worker_pid=99, conn=conn)
        finally:
            conn.rollback()


def claim_with_round_table_locked(run_id):
    """独立连接的轮次表锁导致融合读取超时，认领仍失败关闭。"""
    require_isolated()
    from core.storage.operations.permits import ClaimUnavailable

    def claim():
        with store._connect() as conn:
            conn.execute("SET LOCAL lock_timeout='50ms'")
            try:
                store.claim_run(run_id, execution_id=uuid4().hex, worker_pid=99, conn=conn)
            except ClaimUnavailable as exc:
                return str(exc)
            return None

    with ThreadPoolExecutor(1) as pool, store._connect() as holder:
        holder.execute(f"LOCK TABLE {store._table('operation_batch_rounds')} IN ACCESS EXCLUSIVE MODE")
        return pool.submit(claim).result(timeout=3)
