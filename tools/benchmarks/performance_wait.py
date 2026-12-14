"""合成任务创建与等待。"""
from __future__ import annotations

import os
import time
from typing import Any, Callable


def _wait_until(
    predicate: Callable[[], bool], *, timeout: float, interval: float = 0.01,
) -> bool:
    """Poll a local/DB observation with a bounded monotonic deadline."""
    deadline = time.perf_counter() + max(0.0, float(timeout))
    while True:
        if predicate():
            return True
        remaining = deadline - time.perf_counter()
        if remaining <= 0:
            return False
        time.sleep(min(max(0.001, float(interval)), remaining))


def _restore_environment_value(name: str, previous: str | None) -> None:
    if previous is None:
        os.environ.pop(name, None)
    else:
        os.environ[name] = previous


def _create_native_runs(
    *,
    task_gateway: Any,
    batch_id: int,
    account_ids: list[int],
    task_type: str,
    phase: str,
    count: int,
    token: str,
    enqueue_times: dict[int, float],
    phase_by_run: dict[int, str],
) -> list[int]:
    """Persist native task/run rows through the durable submission helper."""
    run_ids: list[int] = []
    for index in range(count):
        source_id = f"performance:{token}:{phase}:{index}"
        submission = task_gateway.submit_durable_operation(
            task_type=task_type,
            account_id=account_ids[index % len(account_ids)],
            email=f"performance-{index % len(account_ids)}@example.test",
            trigger=f"performance_{phase}",
            batch_id=batch_id,
            batch_ordinal=index + 1,
            data={
                "synthetic": True,
                "network": "none",
                "phase": phase,
                "ordinal": index,
            },
            source_id=source_id,
            idempotency_key=source_id,
            dispatch=False,
        )
        if not isinstance(submission, dict) or not submission.get("accepted"):
            raise RuntimeError(f"合成 {phase} 任务没有创建 durable run")
        run_id = int(submission.get("run_id") or 0)
        if run_id <= 0:
            raise RuntimeError(f"合成 {phase} 任务没有返回 durable run id")
        # The timestamp is taken immediately after the committed command
        # returns, before any next enqueue operation. It is not generated from
        # an arithmetic sequence or copied from a database timestamp.
        enqueue_times[run_id] = time.perf_counter()
        phase_by_run[run_id] = phase
        run_ids.append(run_id)
    return run_ids


def _durable_statuses(operation: Any, run_ids: list[int]) -> dict[int, str]:
    statuses: dict[int, str] = {}
    for run_id in run_ids:
        run = operation.get_run(run_id)
        statuses[run_id] = str((run or {}).get("status") or "missing")
    return statuses


def _wait_for_success(operation: Any, run_ids: list[int], *, timeout: float) -> dict[int, str]:
    latest: dict[int, str] = {}

    def all_success() -> bool:
        nonlocal latest
        latest = _durable_statuses(operation, run_ids)
        return all(status == "success" for status in latest.values())

    if not _wait_until(all_success, timeout=timeout, interval=0.02):
        latest = _durable_statuses(operation, run_ids)
        raise RuntimeError(f"durable synthetic runs 未全部成功: {latest}")
    return latest
