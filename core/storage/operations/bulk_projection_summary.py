"""在调用方的事务中更新批次汇总、完成状态和旧批次投影。"""

from __future__ import annotations

from sqlalchemy import select, update, func, case, or_, literal
from core.storage.orm import bulk_commands as orm
from core.storage.orm.operation_bulk_models import (
    OperationBatchControl as Control,
    OperationBatchRound as Round,
    OperationTargetRound as Target,
)
from core.storage.orm.operation_entities import OperationBatch as Batch

from core.storage.operations.bulk_common import BulkError, add_counts


def update_round_summaries(cur, rounds: dict, count_deltas: dict, metric_deltas: dict) -> None:
    for round_id, delta in count_deltas.items():
        values = add_counts(rounds[round_id]["counts"], delta)
        metrics = _metric_delta(rounds[round_id]["metrics"], metric_deltas[round_id])
        orm.execute(
            cur,
            update(Round)
            .values(
                counts=orm.payload(values),
                metrics=orm.payload(metrics),
                summary_revision=Round.summary_revision + 1,
            )
            .where(Round.id == round_id),
        )


def update_batch_summary(cur, batch_id: int, controls: dict, count_delta: dict, metric_delta: dict) -> dict:
    values = add_counts(controls["counts"], count_delta)
    metrics = _metric_delta(controls["metrics"], metric_delta)
    orm.execute(
        cur,
        update(Control)
        .values(
            counts=orm.payload(values),
            metrics=orm.payload(metrics),
            summary_revision=Control.summary_revision + 1,
            projected_at=func.now(),
        )
        .where(Control.batch_id == batch_id),
    )
    return values


def _metric_delta(original: dict, delta: dict) -> dict:
    result = dict(original)
    for key, value in delta.items():
        result[key] = int(result.get(key, 0)) + value
        if result[key] < 0:
            raise BulkError("projection_metrics_invalid", "结果维度计数出现负数", 500)
    return result


def _complete_rounds(cur, batch_id: int) -> None:
    orm.execute(
        cur,
        update(Round)
        .values(state="completed", completed_at=func.now(), completion_reason="finished")
        .where(
            Round.batch_id == batch_id,
            Round.state.in_(["active", "settling"]),
            or_(Round.materialized_count == Round.target_count, Round.unmaterialized_bucket == "cancelled"),
            ~select(Target.id)
            .where(
                Target.round_id == Round.id,
                or_(Target.chain_state != "closed", Target.source_revision != Target.applied_revision),
            )
            .exists(),
        ),
    )
    orm.execute(
        cur,
        update(Control)
        .values(state="ended", is_paused=False)
        .where(
            Control.batch_id == batch_id,
            ~select(Round.id)
            .where(Round.batch_id == Control.batch_id, Round.state.in_(["preparing", "active", "settling"]))
            .exists(),
        ),
    )


def _sync_legacy(cur, batch_id: int, values: dict) -> None:
    running = values.get("running", 0) + values.get("waiting", 0)
    queued = values.get("queued", 0) + values.get("pending_submit", 0) + values.get("waiting_account", 0)
    if running:
        status = "running"
    elif queued:
        status = "queued"
    elif values.get("attention_required", 0):
        status = "attention_required"
    elif values.get("partial_success", 0) or (values.get("failed", 0) and values.get("success", 0)):
        status = "partial_success"
    elif values.get("failed", 0):
        status = "failed"
    elif values.get("success", 0):
        status = "success"
    elif values.get("cancelled", 0):
        status = "cancelled"
    else:
        status = "unsupported"
    orm.execute(
        cur,
        update(Batch)
        .values(
            status=status,
            queued_count=queued,
            running_count=running,
            success_count=values.get("success", 0),
            partial_count=values.get("partial_success", 0),
            failed_count=values.get("failed", 0),
            attention_count=values.get("attention_required", 0),
            cancelled_count=values.get("cancelled", 0),
            skipped_count=values.get("not_executed", 0),
            completed_at=case(
                (literal(queued + running) == 0, func.coalesce(Batch.completed_at, func.now())), else_=None
            ),
        )
        .where(Batch.id == batch_id),
    )
