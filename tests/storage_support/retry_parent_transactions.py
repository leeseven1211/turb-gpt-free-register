"""父任务收口的固定事务和独立状态；测试不接收连接或游标。"""
from contextlib import contextmanager
from contextvars import ContextVar
import json
from core.storage.operations import store
from core.storage.operations.bulk_retry_reconcile import reconcile_parents_many
from tests.storage_support.isolation import require_isolated

_active = ContextVar("retry_parent_fixture_connection", default=None)


@contextmanager
def scope():
    require_isolated()
    with store._connect() as conn:
        token = _active.set(conn)
        try:
            yield
        finally:
            _active.reset(token)


def _connection():
    require_isolated()
    conn = _active.get()
    if conn is None:
        raise RuntimeError("父任务夹具必须在所属事务内调用")
    return conn


def reconcile(parent_ids, child_ids=()):
    with _connection().cursor() as cur:
        return reconcile_parents_many(cur, parent_ids, child_task_ids=child_ids)


def task_priorities(parent_ids):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT status,target_status FROM {store._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id", (parent_ids,))
        return list(cur.fetchall())


def run_diagnostics(run_ids):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT status,diagnostic_revision,diagnostic FROM {store._table('operation_runs')} "
                    "WHERE id=ANY(%s) ORDER BY id", (run_ids,))
        return list(cur.fetchall())


def task_status(task_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT status FROM {store._table('operation_tasks')} WHERE id=%s", (task_id,))
        return cur.fetchone()["status"]


def terminal_audit(run_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT status,result_summary FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
        return dict(cur.fetchone())


def mark_automatic_child(child_id):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} "
                    "SET data=data || '{\"registration_completion\":true}'::jsonb WHERE id=%s", (child_id,))


def parent_run_count(task_ids, *, reopened=False):
    with _connection().cursor() as cur:
        suffix = " AND run_no=2 AND status='waiting'" if reopened else ""
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE task_id=ANY(%s){suffix}", (task_ids,))
        return cur.fetchone()["n"]


def coordinator_lease(run_id):
    with _connection().cursor() as cur:
        cur.execute(f"INSERT INTO {store._table('account_operation_leases')} "
                    "(account_id,resource_family,run_id,lease_token,expires_at) "
                    "VALUES (77,'completion_coordinator',%s,'lease',now()+interval '1 hour')", (run_id,))


def lease_count(run_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('account_operation_leases')} WHERE run_id=%s", (run_id,))
        return cur.fetchone()["n"]


def unknown_refresh_hint(child):
    with _connection().cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET task_type='token_refresh' WHERE id=%s", (child["id"],))
        cur.execute(f"UPDATE {store._table('operation_runs')} "
                    "SET result_summary=%s::jsonb,error_code='remote_unknown' WHERE id=%s",
                    (json.dumps({"outcome": "request_unknown", "cause_code": "password_page_error",
                        "failure_stage": "refresh-password", "failure_event_id": "event-7"}), child["run"]["id"]))


def parent_summary(task_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT t.status,r.result_summary FROM {store._table('operation_tasks')} t "
                    f"JOIN {store._table('operation_runs')} r ON r.id=t.last_run_id WHERE t.id=%s", (task_id,))
        return cur.fetchone()
