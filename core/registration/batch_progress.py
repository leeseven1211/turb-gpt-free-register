"""注册批次仅归并一次，读取重跑资格、进度和展示时共用同一组任务。"""
from __future__ import annotations

from dataclasses import dataclass


ACTIVE_JOB_STATUSES = frozenset({"pending", "running", "stopping", "cancelling", "settling", "waiting"})


@dataclass(frozen=True)
class ProgressBatch:
    batch_id: str
    rows: list[dict]
    roots: dict[int, dict]
    slots: dict[int, list[dict]]
    current: list[dict]


def group_progress_batch(rows: list[dict]) -> ProgressBatch:
    """按根任务的有效批次分组，重试序号相同时以任务编号较大者为准。"""
    roots = {int(row["id"]): row for row in rows if not row.get("root_job_id")}
    slots: dict[int, list[dict]] = {}
    batch_id = ""
    batch_rows = []
    for row in rows:
        root_id = int(row.get("root_job_id") or row["id"])
        root = roots.get(root_id, row)
        effective = str(row.get("effective_batch_id") or root.get("batch_id") or row.get("batch_id") or "")
        if not effective:
            continue
        if not batch_id:
            batch_id = effective
        if effective == batch_id:
            batch_rows.append(row)
            slots.setdefault(root_id, []).append(row)
    current = []
    for attempts in slots.values():
        if len(attempts) > 1:
            attempts.sort(key=lambda row: (int(row.get("retry_attempt") or 0), int(row["id"])))
        current.append(attempts[-1])
    return ProgressBatch(batch_id, batch_rows, roots, slots, current)
