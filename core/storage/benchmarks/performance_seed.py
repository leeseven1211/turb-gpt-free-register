"""账号和终态历史的隔离合成建数。"""
from __future__ import annotations

import json
import uuid
from typing import Any


def _seed_accounts(*, rows: int, record_store: Any, postgres_store: Any) -> list[int]:
    """Insert real row-level account records and return their database IDs."""
    from .isolation import require_isolated
    require_isolated()
    record_store.init()
    from psycopg.rows import dict_row

    from core.storage.records import ACCOUNTS

    account_ids: list[int] = []
    with postgres_store.connect(row_factory=dict_row) as connection:
        for index in range(rows):
            account_ids.append(
                int(
                    record_store.insert_row(
                        ACCOUNTS,
                        {
                            "email": f"performance-{index}@example.test",
                            "email_source": "synthetic",
                            "archived": False,
                            "account_status": "active",
                            "plan_type": "free",
                            "current_plan_type": "free",
                        },
                        conn=connection,
                    )
                )
            )
    return account_ids


def _seed_terminal_operation_history(
    *, rows: int, operation: Any, postgres_store: Any, account_ids: list[int],
) -> dict[str, int]:
    """Bulk-seed terminal task/run history for the real task-center list path.

    The rows are inserted in one PostgreSQL transaction rather than through a
    synthetic Python loop.  They are deliberately terminal and use their own
    source system, so the durable dispatcher will never claim them.  The
    generated history is still the same schema and row model consumed by
    ``operation.list_tasks`` and the ``/api/operations`` route.
    """
    from .isolation import require_isolated
    require_isolated()
    if rows < 2000:
        raise ValueError("任务中心历史压力要求至少 2000 条终态 task/run")
    if not account_ids:
        raise ValueError("任务中心历史压力需要至少一个合成账号")

    batch = operation.create_runtime_batch(
        batch_type="performance_history",
        title="Synthetic terminal task history for list benchmark",
        requested_count=rows,
        trigger="performance_history",
        data={"synthetic": True, "network": "none", "terminal_history": True},
    )
    batch_id = int(batch["id"])
    token = uuid.uuid4().hex
    task_table = postgres_store.qualified("operation_tasks")
    run_table = postgres_store.qualified("operation_runs")
    batch_table = postgres_store.qualified("operation_batches")
    source_system = "performance_history"
    task_prefix = f"{token}:task:%"

    with postgres_store.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"""
            INSERT INTO {task_table} (
                task_uuid, source_system, source_id, batch_id, task_type,
                target_type, target_id, account_id, email_snapshot,
                requested_action, status, target_status, current_stage,
                next_actions, trigger, created_at, updated_at, completed_at,
                data
            )
            SELECT
                concat(%s::text, '-task-', series.ordinal::text),
                %s::text,
                concat(%s::text, ':task:', series.ordinal::text),
                %s::bigint,
                'performance.history',
                'account',
                series.account_id,
                series.account_id,
                concat('performance-history-', series.ordinal::text, '@example.test'),
                'performance.history',
                'success',
                'completed',
                'complete',
                '[]'::jsonb,
                'performance_history',
                series.created_at,
                series.created_at,
                series.created_at,
                jsonb_build_object(
                    'synthetic', true,
                    'network', 'none',
                    'terminal_history', true,
                    'ordinal', series.ordinal
                )
            FROM (
                SELECT
                    ordinal,
                    (%s::bigint[])[
                        mod(ordinal, %s::bigint)::integer + 1
                    ] AS account_id,
                    now() - (ordinal * interval '1 second') AS created_at
                FROM generate_series(0, %s::bigint - 1) AS generated(ordinal)
            ) AS series
            """,
            (
                token,
                source_system,
                token,
                batch_id,
                account_ids,
                len(account_ids),
                rows,
            ),
        )
        cursor.execute(
            f"""
            INSERT INTO {run_table} (
                run_uuid, task_id, run_no, source_system, source_id, status,
                batch_id, account_id, resource_family, cancellation_token,
                progress_stage, progress_steps, started_at, completed_at,
                duration_ms, result_summary, created_at, data
            )
            SELECT
                concat(%s::text, '-run-', task.id::text),
                task.id,
                1,
                %s::text,
                concat(%s::text, ':run:', task.id::text),
                'success',
                task.batch_id,
                task.account_id,
                'openai_interactive',
                concat(%s::text, '-cancel-', task.id::text),
                'complete',
                '{{}}'::jsonb,
                task.created_at,
                task.completed_at,
                1,
                jsonb_build_object(
                    'synthetic', true,
                    'network', 'none',
                    'terminal_history', true
                ),
                task.created_at,
                task.data
            FROM {task_table} AS task
            WHERE task.batch_id = %s::bigint
              AND task.source_system = %s::text
              AND task.source_id LIKE %s::text
            """,
            (token, source_system, token, token, batch_id, source_system, task_prefix),
        )
        cursor.execute(
            f"""
            UPDATE {task_table} AS task
            SET last_run_id = run.id
            FROM {run_table} AS run
            WHERE run.task_id = task.id
              AND run.source_system = %s::text
              AND run.source_id LIKE %s::text
              AND task.batch_id = %s::bigint
            """,
            (source_system, f"{token}:run:%", batch_id),
        )
        cursor.execute(
            f"""
            UPDATE {batch_table}
            SET status = 'success',
                queued_count = 0,
                running_count = 0,
                success_count = %s::integer,
                completed_at = now(),
                data = data || %s::jsonb
            WHERE id = %s::bigint
            """,
            (
                rows,
                json.dumps(
                    {
                        "synthetic": True,
                        "network": "none",
                        "terminal_history": True,
                    },
                    separators=(",", ":"),
                ),
                batch_id,
            ),
        )
        cursor.execute(
            f"""
            SELECT
                (SELECT COUNT(*) FROM {task_table}
                 WHERE batch_id = %s::bigint AND source_system = %s::text
                   AND source_id LIKE %s::text) AS task_count,
                (SELECT COUNT(*) FROM {run_table}
                 WHERE batch_id = %s::bigint AND source_system = %s::text
                   AND source_id LIKE %s::text) AS run_count,
                (SELECT COUNT(*) FROM {task_table}
                 WHERE batch_id = %s::bigint AND source_system = %s::text
                   AND source_id LIKE %s::text AND last_run_id IS NOT NULL) AS linked_count
            """,
            (
                batch_id, source_system, task_prefix,
                batch_id, source_system, f"{token}:run:%",
                batch_id, source_system, task_prefix,
            ),
        )
        counts = cursor.fetchone()

    task_count, run_count, linked_count = (int(value) for value in counts)
    expected = {"tasks": rows, "runs": rows, "linked_runs": rows}
    actual = {"tasks": task_count, "runs": run_count, "linked_runs": linked_count}
    if actual != expected:
        raise RuntimeError(f"合成任务历史 bulk seed 数量异常: expected={expected} actual={actual}")
    return {"batch_id": batch_id, **actual}
