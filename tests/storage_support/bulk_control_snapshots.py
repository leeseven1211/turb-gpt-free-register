"""批量控制独立快照；调用方不传表名、列名或 SQL 条件。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def events_cancel_requested():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_events')} WHERE event_type='run.cancel_requested' ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def batch_target_rounds_all():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batch_target_rounds')} WHERE TRUE ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def projection_outbox_all():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_projection_outbox')} WHERE TRUE ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def runs_batch_id(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_runs')} WHERE batch_id=%s ORDER BY id", (identity,))
        return [dict(row) for row in cur.fetchall()]


def batch_target_rounds_batch_id(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batch_target_rounds')} WHERE batch_id=%s ORDER BY id", (identity,))
        return [dict(row) for row in cur.fetchall()]


def runs_all():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_runs')} WHERE TRUE ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def account_operation_leases_run_id(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('account_operation_leases')} WHERE run_id=%s ORDER BY account_id,resource_family", (identity,))
        return [dict(row) for row in cur.fetchall()]


def batch_target_rounds_round_id(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batch_target_rounds')} WHERE round_id=%s ORDER BY id", (identity,))
        return [dict(row) for row in cur.fetchall()]


def tasks_all():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_tasks')} WHERE TRUE ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def batch_target_rounds_id(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batch_target_rounds')} WHERE id=%s ORDER BY id", (identity,))
        return [dict(row) for row in cur.fetchall()]


def batch_control_commands_all():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {store._table('operation_batch_control_commands')} WHERE TRUE ORDER BY id")
        return [dict(row) for row in cur.fetchall()]
