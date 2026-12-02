# -*- coding: utf-8 -*-
"""Team 加入协调任务的固定子任务进度读取。"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from typing import Any

from core.operations.presentation import public_result_status
from core.operations.progress import build_progress_snapshot
from core.operations.stages import stage_label
from core.storage.operations import common as _common


_SLOTS = (
    ("invite", "team_invite", "invite_task_id", "invite_run_id"),
    ("accept", "team_accept", "accept_task_id", "accept_run_id"),
)

_BINDING_FIELDS = ("team_id", "invitation_id", "intent_fence")


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value if 0 < value <= 9223372036854775807 else None
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value.isascii() or not value.isdecimal():
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if 0 < number <= 9223372036854775807 else None


def _same_value(left: Any, right: Any) -> bool:
    if left is None or right is None:
        return False
    try:
        return int(left) == int(right)
    except (TypeError, ValueError):
        return str(left) == str(right)


def _mapping(value: Any) -> dict[str, Any]:
    return dict(value) if isinstance(value, Mapping) else {}


def _placeholder(task_id: int | None, run_id: int | None, task_type: str) -> dict[str, Any]:
    item: dict[str, Any] = {
        "task_id": task_id,
        "run_id": run_id,
        "task_type": task_type,
        "available": False,
    }
    return item


def _row_binding_matches(
    task: Mapping[str, Any],
    run: Mapping[str, Any],
    *,
    parent_task_id: int,
    parent_run_id: int,
    expected: Mapping[str, Any],
    expected_task_type: str,
) -> bool:
    if str(task.get("task_type") or "") != expected_task_type:
        return False
    if _positive_int(task.get("parent_task_id")) != parent_task_id:
        return False
    if str(_mapping(task.get("data")).get("deleted_by_user") or "").lower() == "true":
        return False

    run_data = _mapping(run.get("data"))
    if _positive_int(run_data.get("parent_run_id")) != parent_run_id:
        return False
    for key in _BINDING_FIELDS:
        target = expected.get(key)
        if target is None:
            return False
        if key == "team_id" and not _same_value(task.get("team_id"), target):
            return False
        if not _same_value(run_data.get(key), target):
            return False
    return True


def _child_view(
    task: Mapping[str, Any],
    run: dict[str, Any],
    events: list[dict[str, Any]],
    *,
    public_status: bool,
) -> dict[str, Any]:
    task_id = int(task["id"])
    run_id = int(run["id"])
    task_type = str(task.get("task_type") or "")
    snapshot = build_progress_snapshot(task_id, run_id, task_type, run, events)
    failure = snapshot.get("failure") if isinstance(snapshot.get("failure"), Mapping) else {}
    internal_status = str(run.get("status") or "")
    status = public_result_status(internal_status, run.get("result_summary")) if public_status else internal_status
    summary = _mapping(run.get("result_summary"))
    data = _mapping(run.get("data"))
    observed_current = _mapping(snapshot.get("current"))
    current_stage = (
        failure.get("stage")
        or summary.get("failure_stage")
        or summary.get("stage")
        or data.get("failure_stage")
        or data.get("stage")
        or observed_current.get("raw_stage")
        or observed_current.get("step_id")
        or run.get("progress_stage")
    )
    if (
        str(run.get("status") or "").lower() in {"queued", "waiting", "stopping", "cancelling", "settling"}
        and data.get("last_requeue_reason")
        and not (
            failure.get("stage")
            or summary.get("failure_stage")
            or summary.get("stage")
            or data.get("failure_stage")
            or observed_current
        )
    ):
        current_stage = "queued"
    error_info = failure.get("error_info")
    error_message = failure.get("message") or _common._text(run.get("error_message")) or None
    return {
        "task_id": task_id,
        "run_id": run_id,
        "task_type": task_type,
        "status": status,
        "current_stage": current_stage,
        "current_stage_label": stage_label(current_stage) if current_stage else None,
        # 只采用数据库的真实值；没有持久化时长时保持 None。
        "duration_ms": run.get("duration_ms"),
        "started_at": run.get("started_at"),
        "completed_at": run.get("completed_at"),
        "error_message": error_message,
        "error_info": error_info,
        "available": True,
    }


def read_team_join_child_tasks(
    cur,
    *,
    parent_task: Mapping[str, Any],
    parent_run: Mapping[str, Any],
    public_status: bool = False,
) -> list[dict[str, Any]]:
    """按父 Run 固定引用批量读取 invite/accept 子任务。

    这里严格使用选中父 Run 的引用，不根据任务 ID 推导最新 Run，也不递归扫描
    后代。缺少引用或引用校验失败时只返回窄占位，避免把别的执行实例冒充成当前子任务。
    """
    parent_data = _mapping(parent_run.get("data"))
    references: list[tuple[str, str, int, int]] = []
    for slot, task_type, task_key, run_key in _SLOTS:
        task_id = _positive_int(parent_data.get(task_key))
        run_id = _positive_int(parent_data.get(run_key))
        if task_id is None and run_id is None:
            continue
        if task_id is None or run_id is None:
            references.append((slot, task_type, task_id or 0, run_id or 0))
        else:
            references.append((slot, task_type, task_id, run_id))
    if not references:
        return []

    task_ids = sorted({task_id for _, _, task_id, _ in references if task_id > 0})
    run_ids = sorted({run_id for _, _, _, run_id in references if run_id > 0})
    rows: dict[tuple[int, int], tuple[dict[str, Any], dict[str, Any]]] = {}
    if task_ids and run_ids:
        projection = _common._compatibility_run_projection_sql()
        cur.execute(
            f"""
            SELECT t.id AS child_task_id, t.task_type AS child_task_type,
                   t.parent_task_id AS child_parent_task_id, t.team_id AS child_team_id,
                   t.data AS child_data,
                   rr.*, {projection}
            FROM {_common._table('operation_tasks')} t
            JOIN {_common._table('operation_runs')} rr
              ON rr.task_id=t.id AND rr.id=ANY(%s)
            {_common._compatibility_run_joins_sql()}
            WHERE t.id=ANY(%s)
            """,
            (run_ids, task_ids),
        )
        for raw in cur.fetchall():
            value = dict(raw)
            task = {
                "id": value.pop("child_task_id"),
                "task_type": value.pop("child_task_type"),
                "parent_task_id": value.pop("child_parent_task_id"),
                "team_id": value.pop("child_team_id"),
                "data": _common._decode(value.pop("child_data")),
            }
            run = _common._normalize_compatibility_run(_common._row(value) or {})
            rows[(int(task["id"]), int(run["id"]))] = (task, run)

    valid_runs = [run for _, run in rows.values()]
    events_by_run: dict[int, list[dict[str, Any]]] = {int(run["id"]): [] for run in valid_runs}
    if valid_runs:
        cur.execute(
            f"""
            SELECT e.*
            FROM {_common._table('operation_events')} e
            WHERE e.run_id=ANY(%s)
            ORDER BY e.created_at, e.id
            """,
            ([int(run["id"]) for run in valid_runs],),
        )
        for raw in cur.fetchall():
            event = _common._read_event(dict(raw))
            run_id = _positive_int(event.get("run_id"))
            if run_id in events_by_run:
                events_by_run[run_id].append(event)

    expected = {key: parent_data.get(key) for key in _BINDING_FIELDS}
    parent_task_id = int(parent_task["id"])
    parent_run_id = int(parent_run["id"])
    result: list[dict[str, Any]] = []
    for _, task_type, task_id, run_id in references:
        if task_id <= 0 or run_id <= 0:
            result.append(_placeholder(task_id or None, run_id or None, task_type))
            continue
        pair = rows.get((task_id, run_id))
        if pair is None:
            result.append(_placeholder(task_id, run_id, task_type))
            continue
        task, run = pair
        if not _row_binding_matches(
            task,
            run,
            parent_task_id=parent_task_id,
            parent_run_id=parent_run_id,
            expected=expected,
            expected_task_type=task_type,
        ):
            result.append(_placeholder(task_id, run_id, task_type))
            continue
        result.append(_child_view(
            task,
            run,
            events_by_run.get(run_id, []),
            public_status=public_status,
        ))
    return result


def read_team_member_role_child_tasks(
    cur,
    *,
    parent_task: Mapping[str, Any],
    parent_run: Mapping[str, Any],
    public_status: bool = False,
    task_type: str = "team_member_roles",
) -> list[dict[str, Any]]:
    """成员操作父任务按固定执行轮次读取完整子任务，不经过摘要列表上限。"""
    data = _mapping(parent_run.get("data"))
    if data.get("identity_child") is True:
        return []
    round_key = "leave_round_run_id" if task_type == "team_member_leave" else "role_round_run_id"
    round_run_id = _positive_int(data.get(round_key)) or int(parent_run["id"])
    cur.execute(
        f"""
        SELECT t.id AS child_task_id,t.task_type AS child_task_type,
               t.data AS child_data,rr.*
        FROM {_common._table('operation_tasks')} t
        JOIN LATERAL (
            SELECT r.* FROM {_common._table('operation_runs')} r
            WHERE r.task_id=t.id ORDER BY r.run_no DESC,r.id DESC LIMIT 1
        ) rr ON TRUE
        WHERE t.parent_task_id=%s AND t.source_system='team_management'
          AND t.task_type=%s AND t.team_id=%s
          AND t.data->>'coordinator_run_id'=%s
          AND COALESCE(t.data->>'deleted_by_user','false')<>'true'
        ORDER BY t.id
        """,
        (int(parent_task["id"]), task_type, parent_task.get("team_id"), str(round_run_id)),
    )
    children = []
    for raw in cur.fetchall():
        value = dict(raw)
        task = {"id": value.pop("child_task_id"), "task_type": value.pop("child_task_type")}
        task_data = _mapping(_common._decode(value.pop("child_data")))
        binding_keys = (("team_id", "workspace_id") if task_type == "team_member_leave" else
                        ("team_id", "workspace_id", "manager_account_id", "manager_revision", "role"))
        if any(str(task_data.get(key)) != str(data.get(key)) for key in binding_keys):
            continue
        run = _common._normalize_compatibility_run(_common._row(value) or {})
        children.append((task, run, _mapping(task_data.get("member"))))
    if task_type == "team_member_leave":
        by_member = {str(member.get("member_id")): (task, run, member) for task, run, member in children}
        children = list(by_member.values())
    run_ids = [int(run["id"]) for _, run, _ in children]
    events = {run_id: [] for run_id in run_ids}
    if run_ids:
        cur.execute(
            f"SELECT e.* FROM {_common._table('operation_events')} e "
            "WHERE e.run_id=ANY(%s) ORDER BY e.created_at,e.id", (run_ids,),
        )
        for raw in cur.fetchall():
            event = _common._read_event(dict(raw))
            events[int(event["run_id"])].append(event)
    member_ids = [int(member["member_id"]) for _, _, member in children if member.get("member_id")]
    names = {}
    from core.storage import postgres
    cur.execute("SELECT to_regclass(%s) IS NOT NULL AS ready", (postgres.qualified("team_members"),))
    if member_ids and cur.fetchone()["ready"]:
        cur.execute(
            f"SELECT id,email FROM {postgres.qualified('team_members')} WHERE team_id=%s AND id=ANY(%s)",
            (parent_task.get("team_id"), member_ids),
        )
        names = {int(row["id"]): row.get("email") for row in cur.fetchall()}
    result = []
    for task, run, member in children:
        member_id = _positive_int(member.get("member_id"))
        email = names.get(member_id)
        item = _child_view(task, run, events[int(run["id"])], public_status=public_status)
        item.update(member_id=str(member_id) if member_id else None, email=email,
                    label=email or f"成员 #{member_id}")
        result.append(item)
    return result


def attach_child_tasks(progress: dict[str, Any], child_tasks: list[dict[str, Any]]) -> dict[str, Any]:
    """写入固定子任务结果并让轮询修订号覆盖子状态变化。"""
    outcome = progress.setdefault("outcome", {})
    outcome["child_tasks"] = child_tasks
    progress["revision"] = hashlib.sha256(
        json.dumps(progress, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")
    ).hexdigest()[:16]
    return progress
