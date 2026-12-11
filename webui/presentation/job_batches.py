"""注册批次的尝试归并与进度汇总。"""
from __future__ import annotations

from core import db
from core.operations.presentation import public_result_status
from core.operations.progress import registration_progress_summary
from webui.presentation.job_rows import _compact_job_for_list


def _job_status_counts(rows: list[dict], *, public_status: bool = False) -> dict:
    counts: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status") or "unknown")
        if public_status:
            status = public_result_status(status, row)
        counts[status] = counts.get(status, 0) + 1
    counts["active"] = sum(int(counts.get(s, 0) or 0) for s in ("pending", "running", "stopping"))
    return counts


def _progress_batch_slots(rows: list[dict]) -> tuple[str, dict[int, dict], dict[int, list[dict]]]:
    """按根任务归并重试，并确定实际展示的尝试；查询快照和渲染共用同一规则。"""
    roots = {
        int(row.get("id") or 0): row
        for row in rows
        if not row.get("root_job_id")
    }

    def effective_batch_id(row: dict) -> str:
        if row.get("effective_batch_id"):
            return str(row.get("effective_batch_id") or "")
        root = roots.get(int(row.get("root_job_id") or row.get("id") or 0), row)
        return str(root.get("batch_id") or row.get("batch_id") or "")

    latest = next((row for row in rows if effective_batch_id(row)), None)
    if latest is None:
        return "", roots, {}
    batch_id = effective_batch_id(latest)
    batch_rows = [row for row in rows if effective_batch_id(row) == batch_id]

    slot_rows: dict[int, list[dict]] = {}
    for row in batch_rows:
        root_id = int(row.get("root_job_id") or row.get("id") or 0)
        slot_rows.setdefault(root_id, []).append(row)
    for attempts in slot_rows.values():
        attempts.sort(key=lambda row: (int(row.get("retry_attempt") or 0), int(row.get("id") or 0)))
    return batch_id, roots, slot_rows


def _current_slot_attempt(attempts: list[dict]) -> dict:
    return max(attempts, key=lambda row: (int(row.get('retry_attempt') or 0), int(row.get('id') or 0)))


def _current_progress_jobs(rows: list[dict]) -> list[dict]:
    return [_current_slot_attempt(attempts) for attempts in _progress_batch_slots(rows)[2].values()]


def _job_attempts_summary(attempts: list[dict], current: dict, compact: dict, *, public_status: bool) -> list[dict]:
    items = []
    for row in attempts:
        attempt = compact if row is current else _compact_job_for_list(row, include_progress=False, public_status=public_status)
        items.append({
            "id": int(row.get("id") or 0),
            "retry_attempt": int(row.get("retry_attempt") or 0),
            "job_type": str(row.get("job_type") or "registration"),
            "status": str(attempt.get("status") or "pending"),
            "started_at": row.get("started_at"),
            "completed_at": row.get("completed_at"),
            "error_message": str(attempt.get("error_message") or "")[:240] or None,
            "error_info": attempt.get("error_info") or {},
            "warning_summary": str(attempt.get("warning_summary") or "")[:240] or None,
            "internal_retry_count": int(attempt.get("internal_retry_count") or 0),
        })
    return items


def _latest_progress_batch(rows: list[dict], *, summarize_routes: bool = False, public_status: bool = False,
                           progress_detail: bool = True) -> dict | None:
    """构造批次 TaskSlot 进度；人工重试不重复增加批次任务数。"""
    batch_id, roots, slot_rows = _progress_batch_slots(rows)
    if not batch_id:
        return None
    batch_rows = [row for attempts in slot_rows.values() for row in attempts]
    latest = batch_rows[0]
    selected_rows: list[dict] = []
    items: list[dict] = []
    for root_id, attempts in slot_rows.items():
        current = _current_slot_attempt(attempts)
        root = roots.get(root_id) or attempts[0]
        selected_rows.append(current)
        compact = _compact_job_for_list(
            current, include_progress=progress_detail, summarize_routes=summarize_routes, public_status=public_status,
        )
        if progress_detail:
            compact["attempts"] = _job_attempts_summary(attempts, current, compact, public_status=public_status)
        else:
            compact["progress"] = registration_progress_summary(
                str(current.get("job_type") or "registration"), compact["status"], current,
            )
            if compact.get('diagnostic_state') in {'ready', 'stale'}:
                from core.operations.presentation import diagnostic_failure

                compact['progress']['failure'] = diagnostic_failure(current)
            for key in ("otp_evidence", "debug_capture_summary", "failure_diagnostics_summary"):
                compact.pop(key, None)
            if str(compact.get("status") or "").lower() == "success":
                for key in ("diagnostic", "diagnostic_state", "diagnostic_revision"):
                    compact.pop(key, None)
        compact.update({
            "root_job_id": root_id,
            "batch_id": batch_id,
            "batch_index": int(
                (root.get("batch_index") if root is not current else None)
                or current.get("slot_batch_index")
                or root.get("batch_index")
                or current.get("batch_index")
                or 1
            ),
            "batch_size": int(root.get("batch_size") or len(slot_rows)),
            "retry_count": max(
                int(current.get("slot_retry_count") or 0),
                max(int(row.get("retry_attempt") or 0) for row in attempts),
            ),
        })
        items.append(compact)

    items.sort(key=lambda row: (int(row.get("batch_index") or 0), int(row.get("root_job_id") or 0)))
    selected_rows.sort(key=lambda row: int(
        (roots.get(int(row.get("root_job_id") or row.get("id") or 0)) or {}).get("batch_index")
        or row.get("slot_batch_index")
        or row.get("batch_index")
        or 0
    ))
    counts = _job_status_counts(selected_rows, public_status=public_status)
    stage_counts: dict[str, dict] = {}
    failure_counts: dict[str, dict] = {}
    for item in items:
        progress = item.get("progress") or {}
        for location, target in ((progress.get("current"), stage_counts), (progress.get("failure"), failure_counts)):
            if not location:
                continue
            key = str(location.get("step_id") or "unknown")
            bucket = target.setdefault(key, {"step_id": key, "label": location.get("label") or "失败位置未记录", "count": 0})
            bucket["count"] += 1
    all_terminal = all(str(row.get("status") or "") not in {"pending", "running", "stopping"} for row in selected_rows)
    return {
        "batch_id": batch_id,
        "total": len(slot_rows),
        "workers": int(latest.get("batch_workers") or 1),
        "created_at": min(
            (str(row.get("slot_min_created_at") or row.get("created_at") or "")
             for row in batch_rows if (row.get("slot_min_created_at") or row.get("created_at"))),
            default="",
        ),
        "started_at": min((str(row.get("started_at") or "") for row in batch_rows if row.get("started_at")), default=""),
        "completed_at": max((str(row.get("completed_at") or "") for row in selected_rows if row.get("completed_at")), default="") if all_terminal else "",
        "status_counts": counts,
        "current_stage_counts": list(stage_counts.values()),
        "failure_stage_counts": list(failure_counts.values()),
        "stages": [
            {"key": key, "label": "本次总耗时" if key == "complete" else label}
            for key, label in db.JOB_PROGRESS_STAGES
        ],
        "items": items,
    }
