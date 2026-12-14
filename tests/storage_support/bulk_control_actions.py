"""控制结算的固定故障点、计数与竞态调度；不暴露数据库执行能力。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from core.storage.operations import bulk, bulk_control, bulk_control_requests, bulk_runtime, store
from tests.storage_support.isolation import require_isolated


def settlement_statement_markers(command):
    require_isolated()
    markers = []
    original = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        markers.append(None)
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, "execute", measured):
        bulk.settle_control(command["id"], limit=100)
    return markers


@contextmanager
def claim_control_race(claimed_target, release_claim, control_waiting):
    require_isolated()
    claim_original = bulk.ensure_managed_claim
    require_original = bulk_control_requests.require_row

    def hold_claim(conn, selected_run_id):
        target = claim_original(conn, selected_run_id)
        claimed_target.set()
        if not release_claim.wait(10):
            raise RuntimeError("测试认领等待超时")
        return target

    def observe_control(cur, statement):
        lock = statement._for_update_arg
        if (lock is not None and not lock.read
                and any(table.name == "operation_batch_controls" for table in statement.get_final_froms())):
            control_waiting.set()
        return require_original(cur, statement)

    with patch.object(bulk, "ensure_managed_claim", side_effect=hold_claim), \
            patch.object(bulk_control_requests, "require_row", side_effect=observe_control):
        yield


def cancellation_recorder(called):
    require_isolated()

    def cancel(run_id, *, reason, conn):
        called.append(run_id)
        return store.request_run_cancel(run_id, reason=reason, conn=conn)

    return cancel


def record_parent_receipt_gap(task, run, target):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""UPDATE {store._table('operation_runs')}
            SET status='partial_success',started_at=now(),
                result_summary='{{"awaiting_steps":["codex"]}}'::jsonb WHERE id=%s""", (run["id"],))
        cur.execute(f"""INSERT INTO {store._table('operation_task_dependencies')}
            (parent_source_system,parent_source_id,child_source_system,child_source_id,dependency_type,status,payload)
            VALUES (%s,%s,'test','old-child','account_completion','completed',%s::jsonb) RETURNING id""",
            (task["source_system"], task["source_id"], store._json({"parent_run_id": run["id"] - 1})))
        dependency_id = cur.fetchone()["id"]
        changed = bulk_runtime.record_managed_changes_many(conn, [target["id"], target["id"]])
    return dependency_id, changed
