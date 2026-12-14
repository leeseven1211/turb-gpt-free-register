"""批次公开入口、列表分页和全筛选结果汇总。"""

from __future__ import annotations

from sqlalchemy import select
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
)
from core.storage.orm.bulk_batch_queries import batch_conditions, batch_page, batch_summary

import uuid as uuid

from core.operations.presentation import public_result_status as public_result_status
from core.storage.operations import bulk_schema
from core.storage.operations.bulk_batch_reads import (  # noqa: F401
    get_batch,
    get_round,
    list_rounds,
    list_targets,
)
from core.storage.operations.bulk_batch_round_writes import (  # noqa: F401
    _cancel_preparing,
    create_round,
    fail_round,
    freeze_round,
)
from core.storage.operations.bulk_batch_writes import (  # noqa: F401
    create_batch,
    materialize_targets,
)
from core.storage.operations.bulk_common import (  # noqa: F401
    BulkError,
    add_counts,
    batch_created_bounds,
    connect,
    counts,
    digest,
    dumps,
    guard,
    partial_counts_sql,
    preserve_partial_counts,
    preserve_partial_counts_many,
    public_batch,
    public_reason_target_ids,
    public_round,
    public_target_result,
    receipt,
    request_guard,
    require_row,
    table,
    target_status_sql,
    validate_key,
)
from core.storage.operations.bulk_selections import (  # noqa: F401
    _source_target_filter,
    result_predicate,
    validate_member_scope,
)


def list_batches(*, limit: int = 20, after_id: int | None = None, operation_key=None, **filters) -> dict:
    date_bounds = batch_created_bounds(filters)
    bulk_schema.require_readable()
    clauses = ["c.purge_started_at IS NULL"]
    params: list = []
    if operation_key:
        clauses.append("c.action_key=ANY(%s)")
        params.append([operation_key] if isinstance(operation_key, str) else list(operation_key))
    if filters.get("control_state"):
        values = filters["control_state"]
        values = [values] if isinstance(values, str) else values
        state_clauses = []
        for value in values:
            if value == "paused":
                state_clauses.append("(c.state='active' AND c.is_paused)")
            elif value == "active":
                state_clauses.append("(c.state='active' AND NOT c.is_paused)")
            else:
                state_clauses.append("c.state=%s")
                params.append(value)
        clauses.append("(" + " OR ".join(state_clauses) + ")")
    for op, value in date_bounds:
        clauses.append(f"c.created_at {op} %s")
        params.append(value)
    if filters.get("q"):
        clauses.append("(b.title ILIKE %s OR c.batch_id::text=%s)")
        params.extend(["%" + str(filters["q"])[:120] + "%", str(filters["q"])[:120]])
    page_clauses = list(clauses)
    page_params = list(params)
    if after_id:
        page_clauses.append("c.batch_id<%s")
        page_params.append(int(after_id))
    page_size = max(1, min(100, int(limit)))
    with connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur, batch_page(batch_conditions(operation_key, filters, date_bounds), after_id, page_size)
        )
        raw_rows = [dict(x) for x in orm_result.fetchall()]
        rows = [public_batch(row) for row in preserve_partial_counts_many(cur, raw_rows)]
        summary = {}
        try:
            orm_result = orm.execute(
                cur, batch_summary(batch_conditions(operation_key, filters, date_bounds))
            )
            row = orm_result.fetchone() or {}
            summary = {
                key: int(row.get(key) or 0)
                for key in (
                    "total_batches",
                    "active_batches",
                    "paused_batches",
                    "ended_batches",
                    "success_targets",
                    "partial_success_targets",
                    "failed_targets",
                    "attention_targets",
                )
            }
            summary["failed_targets"] += summary.pop("attention_targets", 0)
            historical = f"""SELECT c.batch_id FROM {table("operation_batch_controls")} c
              JOIN {table("operation_batches")} b ON b.id=c.batch_id
              WHERE {" AND ".join(clauses)} AND coalesce((c.counts->>'attention_required')::bigint,0)>0"""
            scope = "c.batch_id IN (SELECT batch_id FROM historical_batches)"
            cur.execute(
                f"""WITH historical_batches AS MATERIALIZED ({historical})
              SELECT coalesce(sum(n),0) AS n FROM ({partial_counts_sql(scope)}) partials""",
                tuple(params),
            )
            historical_partials = int(cur.fetchone()["n"])
            summary["failed_targets"] -= historical_partials
            summary["partial_success_targets"] += historical_partials
        except Exception:
            summary = {}
        return {
            "items": rows[:page_size],
            "summary": summary,
            "page": {
                "has_more": len(rows) > page_size,
                "next_cursor": rows[page_size - 1]["id"] if len(rows) > page_size else None,
            },
        }


def list_active_batches(*, limit: int = 20) -> list[dict]:
    bulk_schema.init()
    with connect() as conn, conn.cursor() as cur:
        orm_result = orm.execute(
            cur,
            orm.all_columns(Control)
            .where(
                Control.purge_started_at.is_(None),
                ~Control.is_paused,
                select(Round.id)
                .where(Round.batch_id == Control.batch_id, Round.state.in_(["active", "settling"]))
                .exists(),
            )
            .order_by(Control.last_expand_at, Control.batch_id)
            .limit(max(1, min(512, limit))),
        )
        return [dict(x) for x in orm_result.fetchall()]
