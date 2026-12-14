"""固定数据库场景；测试用例、替身和并发编排仍在原测试模块。"""

from core.storage.codex import bulk_submission as storage
from core.storage.operations import bulk_submission as shared, cancellation, common
from tests.storage_support.isolation import require_isolated


def create_runs_database_1(account_ids):
    require_isolated()
    with common._connect() as conn:
        batch = shared.create_batch(
            conn=conn,
            task_type="codex_retry",
            requested_count=len(account_ids),
            trigger="fixture",
            title="停止测试",
        )
        runs = shared.create_specs(
            [
                {
                    "task_type": "codex_retry",
                    "account_id": number,
                    "email": f"stop-{number}@example.test",
                    "source_id": f"stop-fixture-{number}",
                    "batch_id": batch["id"],
                    "data": {},
                }
                for number in account_ids
            ],
            conn=conn,
        )
        storage.project_queued(conn, runs)
    return runs


def shared_cancel_preserves_per_run_reasons_and_terminal_idempotence_database_2(runs):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"UPDATE {common._table('operation_runs')} SET status='success' WHERE id=%s",
            (runs[2]["run_id"],),
        )
        cur.execute(
            f"UPDATE {common._table('operation_tasks')} SET status='success' WHERE id=%s",
            (runs[2]["task_id"],),
        )
        result = cancellation.cancel_runs_many(
            conn,
            [
                {"id": runs[0]["run_id"], "expected_status": "queued", "reason": "reason-one"},
                {"id": runs[1]["run_id"], "expected_status": "queued", "reason": "reason-two"},
                {"id": runs[2]["run_id"], "expected_status": "success", "reason": "ignored"},
            ],
        )
    return result


def shared_cancel_returns_the_original_log_path_for_local_reporting_database_4(run):
    require_isolated()
    with common._connect() as conn:
        reply = cancellation.cancel_runs_many(
            conn,
            [
                {"id": run["run_id"], "expected_status": "queued", "reason": "fixture"},
            ],
        )[run["run_id"]]
    return reply


def missing_exact_run_is_reported_missing_database_2(original):
    require_isolated()
    with common._connect() as conn:
        result = cancellation.cancel_runs_many(
            conn,
            [
                {"id": original["run_id"] + 99, "expected_status": "queued", "reason": "fixture"},
            ],
        )
    return result


def idle_shared_connection_is_not_committed_before_the_caller_database_2(run):
    require_isolated()
    with common._connect() as conn:
        cancellation.cancel_runs_many(
            conn,
            [
                {"id": run["run_id"], "expected_status": "queued", "reason": "fixture"},
            ],
        )
        conn.rollback()
