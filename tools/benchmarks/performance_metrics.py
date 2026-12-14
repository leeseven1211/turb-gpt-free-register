"""合成任务的实际时序汇总。"""
from typing import Any


def phase_metrics(run_ids, completion_times, handler_entered, enqueue_times) -> dict[str, Any]:
    from tools.benchmarks.performance_reads import percentile
    missing = [run_id for run_id in run_ids if run_id not in completion_times]
    if missing:
        raise RuntimeError(f"合成 runs 缺少实际完成计时: {missing[:5]}")
    waits = [
        (handler_entered[run_id] - enqueue_times[run_id]) * 1000.0
        for run_id in run_ids
    ]
    starts = [handler_entered[run_id] for run_id in run_ids]
    completions = [completion_times[run_id] for run_id in run_ids]
    enqueue_span = max(completions) - min(enqueue_times[run_id] for run_id in run_ids)
    service_span = max(completions) - min(starts)
    return {
        "runs": len(run_ids),
        "queue_wait_ms": {
            "p95": round(percentile(waits, 95), 3),
            "max": round(max(waits), 3),
            "source": "measured_monotonic_enqueue_to_executor_handler_entry",
        },
        "elapsed_ms": {
            "enqueue_to_last_completion": round(enqueue_span * 1000.0, 3),
            "first_handler_to_last_completion": round(service_span * 1000.0, 3),
        },
        "throughput_runs_per_second": round(
            len(run_ids) / service_span if service_span > 0 else 0.0,
            3,
        ),
    }
