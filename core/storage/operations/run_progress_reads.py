"""任务当前进度与批量注册进度投影。"""
from __future__ import annotations

import threading
import time
from typing import Iterable
from core.operations.diagnostics import CATALOG_VERSION
from core.operations.progress import build_progress_snapshot
from core.operations.presentation import public_result_status
from core.storage.operations import common as _common
from core.storage.operations.diagnostic_reads import apply_read_state, stored_diagnostic_sql
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)


_PROGRESS_SNAPSHOT_CACHE: dict[int, tuple[float, tuple, dict]] = {}


_PROGRESS_SNAPSHOT_CACHE_LOCK = threading.RLock()


_PROGRESS_SNAPSHOT_CACHE_MAX = 2048


_PROGRESS_SNAPSHOT_CACHE_TTL = 300.0


def get_run_progress(task_id: int, run_id: int, *, public_status: bool = False) -> dict:
    """Build progress from the complete selected Run, independent of event pages."""
    with _task_read_connection() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, task_type, team_id FROM {_common._table('operation_tasks')} WHERE id=%s",
            (int(task_id),),
        )
        task = cur.fetchone()
        if not task:
            raise LookupError("任务不存在")
        cur.execute(
            f"SELECT rr.*, {stored_diagnostic_sql(run_alias='rr')} AS diagnostic_check, {_common._compatibility_run_projection_sql()} "
            f"FROM {_common._table('operation_runs')} rr {_common._compatibility_run_joins_sql()} "
            f"WHERE rr.id=%s AND rr.task_id=%s",
            (int(run_id), int(task_id)),
        )
        run_row = cur.fetchone()
        if not run_row:
            raise LookupError("执行实例不存在")
        cur.execute(
            f"""
            SELECT e.*, r.run_no
            FROM {_common._table('operation_events')} e
            LEFT JOIN {_common._table('operation_runs')} r ON r.id=e.run_id
            WHERE e.task_id=%s AND e.run_id=%s
            ORDER BY e.created_at, e.id
            """,
            (int(task_id), int(run_id)),
        )
        events = [_common._normalize_compatibility_event(_common._read_event(dict(row))) for row in cur.fetchall()]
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
        if str(task["task_type"] or "") in {"team_join", "team_member_roles", "team_member_leave", "team_member_remove"}:
            from core.storage.operations.team_progress import (
                attach_child_tasks,
                read_team_join_child_tasks,
                read_team_member_role_child_tasks,
            )

            member_action = task["task_type"] in {"team_member_roles", "team_member_leave", "team_member_remove"}
            read_children = (read_team_member_role_child_tasks if member_action
                             else read_team_join_child_tasks)
            child_tasks = read_children(
                cur,
                parent_task={**task, "team_id": task.get("team_id")},
                parent_run=run,
                public_status=public_status,
                **({"task_type": task["task_type"]} if member_action else {}),
            )
            if member_action:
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
        cur.execute(
            f"SELECT rr.*, t.task_type, {stored_diagnostic_sql(run_alias='rr')} AS diagnostic_check, {_common._compatibility_run_projection_sql()} "
            f"FROM {_common._table('operation_runs')} rr JOIN {_common._table('operation_tasks')} t ON t.id=rr.task_id "
            f"{_common._compatibility_run_joins_sql()} "
            "WHERE rr.source_system='registration_jobs' AND rr.source_id=ANY(%s) "
            "AND COALESCE(t.data->>'deleted_by_user', 'false') <> 'true'",
            ([str(value) for value in ids],),
        )
        runs = [apply_read_state(_common._normalize_compatibility_run(_common._row(dict(row)) or {}))
                for row in cur.fetchall()]
        if not runs:
            return {}
        run_ids = [int(run["id"]) for run in runs]
        cur.execute(
            f"SELECT run_id, MAX(id) AS last_event_id "
            f"FROM {_common._table('operation_events')} WHERE run_id=ANY(%s) GROUP BY run_id",
            (run_ids,),
        )
        last_event_ids = {
            int(row["run_id"]): int(row["last_event_id"] or 0)
            for row in cur.fetchall()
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
            cur.execute(
                f"SELECT * FROM {_common._table('operation_events')} "
                "WHERE run_id=ANY(%s) ORDER BY created_at, id",
                (pending_ids,),
            )
            for raw in cur.fetchall():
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
