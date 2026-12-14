"""Codex 取消的固定状态竞争与保存点失败注入。"""

from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from core.storage import records
from core.storage.codex import bulk_submission as storage
from core.storage.operations import cancellation, common, store as operations
from tests.storage_support.isolation import require_isolated


@contextmanager
def changed_runs_during_prefetch(original, late_runs):
    require_isolated()
    prefetched = storage.reauthorization_runs

    def mutate_after_prefetch(conn, account_ids):
        selected = prefetched(conn, account_ids)
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE {common._table('operation_runs')} SET status='running',started_at=now() WHERE id=%s",
                (original[0]["run_id"],),
            )
            cur.execute(
                f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s",
                (original[0]["task_id"],),
            )
            cur.execute(
                f"UPDATE {common._table('operation_runs')} SET status='success' WHERE id=%s",
                (original[1]["run_id"],),
            )
            cur.execute(
                f"UPDATE {common._table('operation_tasks')} SET status='success' WHERE id=%s",
                (original[1]["task_id"],),
            )
        late_runs.append(
            operations.retry_runtime_task(
                original[1]["task_id"],
                expected_previous_run_id=original[1]["run_id"],
                conn=conn,
            )
        )
        return selected

    with patch.object(storage, "reauthorization_runs", side_effect=mutate_after_prefetch):
        yield


def cancel_after_outer_write_then_fail(original):
    require_isolated()
    failure = None
    with common._connect() as conn, conn.cursor() as cur:
        records.patch_row(records.ACCOUNTS, 22, {"note": "caller-write"}, conn=conn)
        execute = Cursor.execute

        def fail_after_mutation(cursor, query, *args, **kwargs):
            result = execute(cursor, query, *args, **kwargs)
            if "WITH input AS" in str(query) and "run.cancel_requested" in str(query):
                raise RuntimeError("after cancel SQL")
            return result

        try:
            with patch.object(Cursor, "execute", fail_after_mutation):
                cancellation.cancel_runs_many(
                    conn,
                    [
                        {"id": item["run_id"], "expected_status": "queued", "reason": "fixture"}
                        for item in original
                    ],
                )
        except RuntimeError as error:
            failure = error
    if failure is not None:
        raise failure


def mark_cancellation_accounts_authorized():
    require_isolated()
    return records.patch_rows_where(
        records.ACCOUNTS,
        changes={"access_token": "fixture-at"},
        where="id=ANY(%s)",
        params=(list(range(1, 23)),),
    )


@contextmanager
def finish_before_cancellation(queued, account_id):
    require_isolated()
    cancel = cancellation.cancel_runs_many

    def finish_before_cancel(conn, expected_runs, **kwargs):
        with conn.cursor() as cur:
            cur.execute(
                f"UPDATE {operations._table('operation_runs')} SET status='success' WHERE id=%s",
                (queued["run"]["id"],),
            )
            cur.execute(
                f"UPDATE {operations._table('operation_tasks')} SET status='success' WHERE id=%s",
                (queued["id"],),
            )
        records.patch_row(
            records.ACCOUNTS,
            account_id,
            {
                "codex_execution_status": "empty",
                "codex_last_run_status": "success",
                "codex_active_run_id": 0,
            },
            conn=conn,
        )
        return cancel(conn, expected_runs, **kwargs)

    with patch.object(cancellation, "cancel_runs_many", side_effect=finish_before_cancel):
        yield


def requested_batch_count(batch_id):
    require_isolated()
    with operations._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT requested_count FROM {operations._table('operation_batches')} WHERE id=%s",
            (batch_id,),
        )
        return cur.fetchone()["requested_count"]
