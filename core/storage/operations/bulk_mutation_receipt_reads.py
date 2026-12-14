"""批量变更命令的完整结果及同快照分页。"""

from __future__ import annotations

from sqlalchemy import select
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import OperationMutationReceipt as Receipt


def get_command_result(command_id: int) -> dict:
    from core.storage.operations import bulk_mutations as commands

    commands.init()
    with commands.common._connect() as conn:
        command = commands.get_command(command_id, conn=conn)
        if command["result"] is not None:
            return command["result"]
        with conn.cursor() as cur:
            orm_result = orm.execute(
                cur,
                select(Receipt.chunk_index, Receipt.items)
                .where(Receipt.command_id == int(command_id))
                .order_by(Receipt.chunk_index),
            )
            receipts = list(orm_result.fetchall())
        items = [item for receipt in receipts for item in receipt["items"]]
        return {
            "command_id": int(command_id),
            "operation": command["operation"],
            "items": items,
            "requested_count": len(command["input_targets"]),
            "unique_count": len(command["targets"]),
            "duplicate_count": command["duplicate_count"],
            "updated_count": sum(item["status"] == "updated" for item in items),
            "failed_count": sum(item["status"] == "failed" for item in items),
            "skipped_count": sum(item["status"] == "skipped" for item in items),
        }


def read_receipt_page(command_id: int, *, offset: int, limit: int) -> dict:
    """Read the current Run and item page from the same PostgreSQL snapshot."""
    from core.storage.operations import bulk_mutations as commands

    commands.init()
    with commands.common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            WITH command AS (
                SELECT c.id AS command_id, c.operation, c.task_id, r.id AS run_id,
                       CASE
                           WHEN r.status = 'interrupted' AND r.cancel_requested_at IS NULL
                               AND r.result_summary->>'recovery_reason' = 'worker_restart' THEN 'queued'
                           WHEN r.status IS NOT NULL THEN r.status
                           WHEN (c.result->>'failed_count')::integer = 0 THEN 'success'
                           WHEN (c.result->>'updated_count')::integer > 0 THEN 'partial_success'
                           ELSE 'failed'
                       END AS status,
                       jsonb_array_length(c.input_targets) AS requested_count,
                       jsonb_array_length(c.targets) AS unique_count,
                       c.duplicate_count, c.result
                FROM {commands.common._table(commands._COMMANDS)} c
                LEFT JOIN {commands.common._table("operation_tasks")} t ON t.id = c.task_id
                LEFT JOIN {commands.common._table("operation_runs")} r ON r.id = t.last_run_id
                WHERE c.id = %s
            ), running_items AS MATERIALIZED (
                SELECT receipt.chunk_index, item.value, item.position
                FROM command c
                JOIN {commands.common._table(commands._RECEIPTS)} receipt USING (command_id)
                CROSS JOIN LATERAL jsonb_array_elements(receipt.items)
                    WITH ORDINALITY AS item(value, position)
                WHERE c.result IS NULL
            ), running_counts AS (
                SELECT count(*) AS item_count,
                       count(*) FILTER (WHERE value->>'status' = 'updated') AS updated_count,
                       count(*) FILTER (WHERE value->>'status' = 'skipped') AS skipped_count,
                       count(*) FILTER (WHERE value->>'status' = 'failed') AS failed_count
                FROM running_items
            ), page AS (
                SELECT page_items.value, page_items.chunk_index, page_items.position
                FROM (
                    SELECT value, chunk_index, position FROM running_items
                    UNION ALL
                    SELECT item.value, 0, item.position FROM command c
                    CROSS JOIN LATERAL jsonb_array_elements(c.result->'items')
                        WITH ORDINALITY AS item(value, position)
                ) page_items
                ORDER BY chunk_index, position
                LIMIT %s OFFSET %s
            )
            SELECT command_id, operation, task_id, run_id, status, requested_count, unique_count, duplicate_count,
                   COALESCE(jsonb_array_length(result->'items'), item_count) AS item_count,
                   COALESCE((result->>'updated_count')::integer, updated_count) AS updated_count,
                   COALESCE((result->>'skipped_count')::integer, skipped_count) AS skipped_count,
                   COALESCE((result->>'failed_count')::integer, failed_count) AS failed_count,
                   COALESCE((SELECT jsonb_agg(value ORDER BY chunk_index, position) FROM page), '[]'::jsonb) AS items
            FROM command CROSS JOIN running_counts
        """,
            (command_id, limit, offset),
        )
        row = cur.fetchone()
        if row is None:
            raise LookupError("bulk_command_not_found")
        return dict(row)
