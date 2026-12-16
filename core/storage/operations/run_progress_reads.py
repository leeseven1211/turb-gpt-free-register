"""任务当前进度与批量注册进度投影。"""
from __future__ import annotations

import threading
import time
from typing import Iterable
from core.storage.orm.array_predicates import array_member
from core.operations.diagnostics import CATALOG_VERSION
from core.operations.progress import build_progress_snapshot
from core.operations.presentation import public_result_status
from core.storage.operations import common as _common
from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)
from sqlalchemy import func, select
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import columns, first, rows
from core.storage.orm.operation_compatibility import run_query


_PROGRESS_SNAPSHOT_CACHE: dict[int, tuple[float, tuple, dict]] = {}


_PROGRESS_SNAPSHOT_CACHE_LOCK = threading.RLock()


_PROGRESS_SNAPSHOT_CACHE_MAX = 2048


_PROGRESS_SNAPSHOT_CACHE_TTL = 300.0


def get_run_progress(task_id: int, run_id: int, *, public_status: bool = False) -> dict:
    """Build progress from the complete selected Run, independent of event pages."""
    with _task_read_connection() as conn, conn.cursor() as cur:
        task = first(conn, select(Task.id, Task.task_type, Task.team_id).where(Task.id == int(task_id)))
        if not task:
            raise LookupError("任务不存在")
        statement, rr, _ = run_query()
        run_row = first(conn, statement.where(rr.id == int(run_id), rr.task_id == int(task_id)))
        if not run_row:
            raise LookupError("执行实例不存在")
        selected = rows(conn, select(*columns(Event), Run.run_no).outerjoin(Run, Run.id == Event.run_id).where(
            Event.task_id == int(task_id), Event.run_id == int(run_id),
        ).order_by(Event.created_at, Event.id))
        events = [_common._normalize_compatibility_event(_common._read_event(row)) for row in selected]
        events.sort(key=_common._event_time_sort_key)
        run = apply_read_state(_common._normalize_compatibility_run(_common._row(dict(run_row)) or {}))
        internal_status = run.get("status")
        if public_status:
            run["status"] = public_result_status(internal_status, run.get("result_summary"))
        result = build_progress_snapshot(
            int(task["id"]),
            int(run["id"]),
            str(task["task_type"] or ""),
            run,
            events,
        )
        if public_status and internal_status != run.get("status"):
            result["outcome"]["internal_status"] = internal_status
        if str(task["task_type"] or "") in {
            "team_probe", "team_sync", "team_reverify", "team_join_request", "team_join",
            "team_member_roles", "team_member_leave", "team_member_remove",
        }:
            from core.storage.operations.team_coordinator_progress import _read_coordinator_children
            from core.storage.operations.team_progress import (
                attach_child_tasks,
                read_team_join_child_tasks,
                read_team_member_role_child_tasks,
            )

            member_action = task["task_type"] in {"team_member_roles", "team_member_leave", "team_member_remove"}
            read_children = (read_team_member_role_child_tasks if member_action else
                             read_team_join_child_tasks if task["task_type"] == "team_join" else
                             _read_coordinator_children)
            child_tasks = read_children(
                cur,
                parent_task={**task, "team_id": task.get("team_id")},
                parent_run=run,
                public_status=public_status,
                **({"task_type": task["task_type"]} if member_action else {}),
            )
            result["outcome"]["is_coordinator"] = (run.get("data") or {}).get("identity_child") is not True
            attach_child_tasks(result, child_tasks)
        return result


def _progress_cache_key(run: dict, last_event_id: int) -> tuple:
    return (
        str(run.get("run_uuid") or ""),
        int(run.get("id") or 0),
        int(last_event_id or 0),
        str(run.get("status") or ""),
        str(run.get("progress_stage") or ""),
        str(run.get("completed_at") or ""),
        int(run.get('diagnostic_revision') or 0), run.get('diagnostic_state'),
        CATALOG_VERSION,
    )


def clear_progress_snapshot_cache() -> None:
    """清空终态 Run 的进度快照缓存；测试或外部直接改事件后使用。"""
    with _PROGRESS_SNAPSHOT_CACHE_LOCK:
        _PROGRESS_SNAPSHOT_CACHE.clear()


def get_registration_progress(job_ids: Iterable[int]) -> dict[int, dict]:
    """批量读取注册页所需的统一 Run 快照，避免每个卡片分别查询数据库。

    注册页每 5 秒轮询一次，而终态 Run 的事件不会继续增长。这里只缓存终态
    Run：活跃 Run 仍每次重算，终态 Run 以事件版本、执行状态及已保存诊断版本为键。
    这样批次里几百个已完成任务不再被重复解析上万条事件。
    """
    ids = sorted({int(value) for value in job_ids if int(value) > 0})
    if not ids:
        return {}
    with _task_read_connection() as conn, conn.cursor() as cur:
        statement, rr, task = run_query(join_task=True, task_fields=("task_type",))
        selected = rows(conn, statement.where(rr.source_system == "registration_jobs", array_member(rr.source_id, [str(value) for value in ids]),
                        func.coalesce(task.data["deleted_by_user"].astext, "false") != "true"))
        runs = [apply_read_state(_common._normalize_compatibility_run(_common._row(dict(row)) or {}))
                for row in selected]
        if not runs:
            return {}
        run_ids = [int(run["id"]) for run in runs]
        selected = rows(conn, select(Event.run_id, func.max(Event.id).label("last_event_id")).where(
            array_member(Event.run_id, run_ids),
        ).group_by(Event.run_id))
        last_event_ids = {
            int(row["run_id"]): int(row["last_event_id"] or 0)
            for row in selected
        }

        now = time.monotonic()
        cached: dict[int, dict] = {}
        pending: list[dict] = []
        with _PROGRESS_SNAPSHOT_CACHE_LOCK:
            for run in runs:
                run_id = int(run["id"])
                key = _progress_cache_key(run, last_event_ids.get(run_id, 0))
                entry = _PROGRESS_SNAPSHOT_CACHE.get(run_id)
                if (
                    str(run.get("status") or "") in _common._TERMINAL_STATUSES
                    and entry is not None
                    and entry[1] == key
                    and now - entry[0] <= _PROGRESS_SNAPSHOT_CACHE_TTL
                ):
                    cached[run_id] = entry[2]
                else:
                    pending.append(run)

        by_run: dict[int, list[dict]] = {}
        pending_ids = [int(run["id"]) for run in pending]
        if pending_ids:
            selected = rows(conn, select(*columns(Event)).where(array_member(Event.run_id, pending_ids)).order_by(Event.created_at, Event.id))
            for raw in selected:
                event = _common._normalize_compatibility_event(_common._read_event(dict(raw)))
                by_run.setdefault(int(event["run_id"]), []).append(event)

    result: dict[int, dict] = {}
    for run in runs:
        task_id, run_id = int(run["task_id"]), int(run["id"])
        if run_id in cached:
            result[int(run["source_id"])] = cached[run_id]
            continue
        events = by_run.get(run_id, [])
        events.sort(key=_common._event_time_sort_key)
        payload = {
            "operation_task_id": task_id,
            "operation_run_id": run_id,
            "progress": build_progress_snapshot(task_id, run_id, str(run["task_type"]), run, events),
        }
        if str(run.get("status") or "") in _common._TERMINAL_STATUSES:
            key = _progress_cache_key(run, last_event_ids.get(run_id, 0))
            with _PROGRESS_SNAPSHOT_CACHE_LOCK:
                _PROGRESS_SNAPSHOT_CACHE[run_id] = (now, key, payload)
                if len(_PROGRESS_SNAPSHOT_CACHE) > _PROGRESS_SNAPSHOT_CACHE_MAX:
                    oldest = min(_PROGRESS_SNAPSHOT_CACHE, key=lambda item: _PROGRESS_SNAPSHOT_CACHE[item][0])
                    _PROGRESS_SNAPSHOT_CACHE.pop(oldest, None)
        result[int(run["source_id"])] = payload
    return result
