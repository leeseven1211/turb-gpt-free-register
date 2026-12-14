"""原生批量重跑的固定事务、窄读取与受限受理入口。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.bulk_operations import adapters
from core.storage import records
from core.storage.operations import bulk_retry_native, store
from tests.storage_support.isolation import require_isolated

_active = ContextVar("native_retry_fixture_connection", default=None)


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
        raise RuntimeError("原生重跑夹具必须在所属事务内调用")
    return conn


@contextmanager
def savepoint():
    with _connection().transaction():
        yield


def submit(targets, context):
    return adapters.submit_chunk(_connection(), targets, context)


def retry_native(specs, operation_key, *, explicit_none=False):
    kwargs = {"claim_stage": None} if explicit_none else {}
    return bulk_retry_native.retry_native_many(_connection(), specs, operation_key=operation_key, **kwargs)


def account(account_id):
    return records.get_row(records.ACCOUNTS, account_id, conn=_connection())


def retry_specs(targets):
    return [{"target_round_id": target["target_round_id"], "task_id": target["source_task_id"],
             "account_id": target["account_id"], "account": account(target["account_id"]),
             "data": {"bulk_target_round_id": target["target_round_id"]}} for target in targets]


def busy_account(account_id, stage, queued_at):
    records.patch_row(records.ACCOUNTS, account_id,
        {f"{stage}_status": "queued", f"{stage}_queued_at": queued_at}, conn=_connection())


def run_data(run_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT data FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
        return cur.fetchone()["data"]


def retry_run_count():
    with _connection().cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE run_no>1")
        return cur.fetchone()["n"]


def current_run_ids(task_ids=None):
    with _connection().cursor() as cur:
        if task_ids is None:
            cur.execute(f"SELECT last_run_id FROM {store._table('operation_tasks')} ORDER BY id")
        else:
            cur.execute(f"SELECT last_run_id FROM {store._table('operation_tasks')} WHERE id=ANY(%s) ORDER BY id", (task_ids,))
        return [row["last_run_id"] for row in cur.fetchall()]


def retry_task_generations():
    with _connection().cursor() as cur:
        cur.execute(f"SELECT task_id,run_no FROM {store._table('operation_runs')} WHERE run_no>1")
        return list(cur.fetchall())


def run_count():
    with _connection().cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
        return cur.fetchone()["n"]


def latest_attempt_facts(task_ids):
    with _connection().cursor() as cur:
        cur.execute(f"""SELECT t.id AS task_id,t.last_run_id,t.status,t.error_code,
            t.data AS task_data,r.*,old.data AS previous_data
            FROM {store._table('operation_tasks')} t
            JOIN {store._table('operation_runs')} r ON r.id=t.last_run_id
            JOIN {store._table('operation_runs')} old ON old.task_id=t.id AND old.run_no=1
            WHERE t.id=ANY(%s) ORDER BY t.account_id""", (task_ids,))
        return list(cur.fetchall())


def queued_event_count(run_ids):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_events')} "
                    "WHERE run_id=ANY(%s) AND event_type='run.queued'", (run_ids,))
        return cur.fetchone()["n"]


def batch_counts(batch_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT status,queued_count,failed_count FROM {store._table('operation_batches')} WHERE id=%s", (batch_id,))
        return dict(cur.fetchone())


def run_batch_id(run_id):
    with _connection().cursor() as cur:
        cur.execute(f"SELECT batch_id FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
        return cur.fetchone()["batch_id"]


def locked_account_submit(targets, context):
    with scope():
        with _connection().cursor() as cur:
            cur.execute(f"SELECT id FROM {records._qualified(records.ACCOUNTS)} WHERE id=1 FOR UPDATE")
            cur.fetchone()
        return submit(targets, context)[0]
