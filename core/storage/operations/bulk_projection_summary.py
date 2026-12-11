"""在调用方的事务中更新批次汇总、完成状态和旧批次投影。"""

from __future__ import annotations

from core.storage.operations.bulk_common import BulkError, add_counts, dumps, table


def update_round_summaries(cur, rounds: dict, count_deltas: dict, metric_deltas: dict) -> None:
    for round_id, delta in count_deltas.items():
        values = add_counts(rounds[round_id]["counts"], delta)
        metrics = _metric_delta(rounds[round_id]["metrics"], metric_deltas[round_id])
        cur.execute(
            f"""UPDATE {table("operation_batch_rounds")} SET counts=%s::jsonb,metrics=%s::jsonb,
              summary_revision=summary_revision+1 WHERE id=%s""",
            (dumps(values), dumps(metrics), round_id),
        )


def update_batch_summary(cur, batch_id: int, controls: dict, count_delta: dict, metric_delta: dict) -> dict:
    values = add_counts(controls["counts"], count_delta)
    metrics = _metric_delta(controls["metrics"], metric_delta)
    cur.execute(
        f"""UPDATE {table("operation_batch_controls")} SET counts=%s::jsonb,metrics=%s::jsonb,
              summary_revision=summary_revision+1,projected_at=now() WHERE batch_id=%s""",
        (dumps(values), dumps(metrics), batch_id),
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
    cur.execute(
        f"""UPDATE {table("operation_batch_rounds")} r SET state='completed',completed_at=now(),completion_reason='finished'
      WHERE r.batch_id=%s AND r.state IN ('active','settling')
        AND (r.materialized_count=r.target_count OR r.unmaterialized_bucket='cancelled')
        AND NOT EXISTS(SELECT 1 FROM {table("operation_batch_target_rounds")} t WHERE t.round_id=r.id
          AND (t.chain_state<>'closed' OR t.source_revision<>t.applied_revision))""",
        (batch_id,),
    )
    cur.execute(
        f"""UPDATE {table("operation_batch_controls")} c SET state='ended',is_paused=FALSE
      WHERE c.batch_id=%s AND NOT EXISTS(SELECT 1 FROM {table("operation_batch_rounds")} r
        WHERE r.batch_id=c.batch_id AND r.state IN ('preparing','active','settling'))""",
        (batch_id,),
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
    cur.execute(
        f"""UPDATE {table("operation_batches")} SET status=%s,queued_count=%s,running_count=%s,
      success_count=%s,partial_count=%s,failed_count=%s,attention_count=%s,cancelled_count=%s,skipped_count=%s,
      completed_at=CASE WHEN %s=0 THEN COALESCE(completed_at,now()) ELSE NULL END WHERE id=%s""",
        (
            status,
            queued,
            running,
            values.get("success", 0),
            values.get("partial_success", 0),
            values.get("failed", 0),
            values.get("attention_required", 0),
            values.get("cancelled", 0),
            values.get("not_executed", 0),
            queued + running,
            batch_id,
        ),
    )
