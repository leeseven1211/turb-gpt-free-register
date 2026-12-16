"""Team 工作区操作与集合加入的固定子执行读取。"""
from __future__ import annotations

from sqlalchemy import select

from core.storage.operations import common as _common
from core.storage.operations.team_progress import _positive_int, _same_value
from core.storage.operations.team_progress_projection import _child_view, _mapping, _placeholder
from core.storage.orm.operation_commands import columns, rows
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.team_entities import TeamJoinItem as Item, TeamJoinRequest as Request


_IDENTITY_TYPES = frozenset({"team_probe", "team_sync", "team_reverify"})
_IDENTITY_FIELDS = ("team_id", "probe_id", "manager_account_id", "manager_revision")


def _references(conn, parent_task, parent_run):
    data = _mapping(parent_run.get("data"))
    kind = parent_task["task_type"]
    if kind in _IDENTITY_TYPES:
        task_id = _positive_int(data.get("identity_task_id"))
        run_id = _positive_int(data.get("identity_run_id"))
        if task_id is None and run_id is None:
            return []
        return [{"task_id": task_id, "run_id": run_id, "task_type": kind}]
    request_id = _positive_int(data.get("request_id") or data.get("join_request_id"))
    if request_id is None:
        return []
    selected = rows(conn, select(Item.task_id, Item.run_id, Item.invitation_id,
        Item.acceptance_status, Item.email_snapshot).join(Request, Request.id == Item.request_id).where(
            Request.id == request_id, Request.team_id == parent_task.get("team_id"),
            Request.task_id == int(parent_task["id"]), Request.run_id == int(parent_run["id"]),
            Item.acceptance_status.in_(("accepted", "reused")),
        ).order_by(Item.ordinal))
    return [{**row, "task_type": "team_join"} for row in selected]


def _load_children(conn, references):
    task_ids = [value for ref in references if (value := _positive_int(ref.get("task_id")))]
    run_ids = [value for ref in references if (value := _positive_int(ref.get("run_id")))]
    if not task_ids or not run_ids:
        return {}, {}
    selected = rows(conn, select(Task.id.label("child_task_id"), Task.task_type.label("child_task_type"),
        Task.parent_task_id.label("child_parent_task_id"), Task.team_id.label("child_team_id"),
        Task.data.label("child_data"), *columns(Run)).join(Run, Run.task_id == Task.id).where(
            Task.id.in_(task_ids), Run.id.in_(run_ids), Task.source_system == "team_management",
        ))
    pairs = {}
    for value in selected:
        task = {"id": value.pop("child_task_id"), "task_type": value.pop("child_task_type"),
                "parent_task_id": value.pop("child_parent_task_id"), "team_id": value.pop("child_team_id"),
                "data": _mapping(value.pop("child_data"))}
        run = _common._normalize_compatibility_run(_common._row(value) or {})
        pairs[(int(task["id"]), int(run["id"]))] = (task, run)
    events = {int(run["id"]): [] for _, run in pairs.values()}
    if events:
        selected = rows(conn, select(*columns(Event)).where(Event.run_id.in_(list(events))).order_by(
            Event.created_at, Event.id))
        for event in selected:
            events[int(event["run_id"])].append(_common._read_event(event))
    return pairs, events


def _valid_binding(parent_task, parent_run, ref, task, run):
    if task["task_type"] != ref["task_type"] or run.get("source_system") != "team_management":
        return False
    child_data = _mapping(task.get("data"))
    run_data = _mapping(run.get("data"))
    if str(child_data.get("deleted_by_user") or "").lower() == "true":
        return False
    parent_data = _mapping(parent_run.get("data"))
    if parent_task["task_type"] in _IDENTITY_TYPES:
        if (run_data.get("identity_child") is not True
                or not _same_value(task.get("parent_task_id"), parent_task["id"])
                or not _same_value(run_data.get("coordinator_run_id"), parent_run["id"])
                or not _same_value(run_data.get("coordinator_task_id"), parent_task["id"])):
            return False
        if any(parent_data.get(key) is not None and not _same_value(run_data.get(key), parent_data[key])
               for key in ("team_id", "probe_id")):
            return False
        # 固定引用可以指向合法更换后的母号，子 Task 与 Run 的身份仍须一致。
        if any(child_data.get(key) is not None and not _same_value(run_data.get(key), child_data[key])
               for key in _IDENTITY_FIELDS):
            return False
        return parent_task.get("team_id") is None or _same_value(task.get("team_id"), parent_task["team_id"])
    if (not _same_value(task.get("team_id"), parent_task.get("team_id"))
            or not _same_value(run_data.get("team_id"), parent_task.get("team_id"))
            or not _same_value(run_data.get("invitation_id"), ref.get("invitation_id"))
            or any(child_data.get(key) is not None and not _same_value(run_data.get(key), child_data[key])
                   for key in ("team_id", "invitation_id", "manager_account_id", "manager_revision"))):
        return False
    # 复用目标由当前固定 Item 的精确引用授权，不要求重建原任务的父链。
    return ref.get("acceptance_status") == "reused" or (
        _same_value(task.get("parent_task_id"), parent_task["id"])
        and _same_value(run_data.get("parent_run_id"), parent_run["id"]))


def _read_coordinator_children(cur, *, parent_task, parent_run, public_status=False):
    """只读所选父 Run 的子执行引用，不从最新任务或其他轮次补齐。"""
    if _mapping(parent_run.get("data")).get("identity_child") is True:
        return []
    references = _references(cur.connection, parent_task, parent_run)
    pairs, events = _load_children(cur.connection, references)
    result = []
    for ref in references:
        task_id = _positive_int(ref.get("task_id"))
        run_id = _positive_int(ref.get("run_id"))
        pair = pairs.get((task_id, run_id))
        if pair is None or not _valid_binding(parent_task, parent_run, ref, *pair):
            result.append(_placeholder(task_id, run_id, ref["task_type"]))
            continue
        task, run = pair
        item = _child_view(task, run, events[int(run["id"])], public_status=public_status)
        if ref.get("email_snapshot"):
            item.update(email=ref["email_snapshot"], label=ref["email_snapshot"])
        result.append(item)
    return result
