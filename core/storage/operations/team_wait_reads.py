"""从选中 Team Run 的延期事实生成等待提示，不改变执行状态。"""
from __future__ import annotations

from collections.abc import Mapping

from sqlalchemy import select

from core.storage.operations import common
from core.storage.orm.operation_commands import rows
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task


_REASONS = frozenset({
    "waiting_child", "waiting_account", "waiting_sync", "waiting_capacity", "waiting_remote",
    "runtime_execution_paused", "execution_scope_entry_failed",
})
_MEMBER_SLOTS = (
    ("remove", "remove_child_run_id"),
    ("leave", "leave_child_run_id"),
    ("role", "role_child_run_id"),
)


def _positive_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None
    if isinstance(value, str) and (not value.isascii() or not value.isdecimal()):
        return None
    parsed = int(value)
    return parsed if 0 < parsed <= 9223372036854775807 else None


def _summary_reference(run):
    """只在固定名单最后一项或身份核验完成后提示汇总。"""
    data = run["data"]
    for prefix, child_key in _MEMBER_SLOTS:
        if data.get(child_key):
            total = _positive_id(data.get("unique_count"))
            ordinal = data.get(f"{prefix}_ordinal")
            if isinstance(ordinal, str) and ordinal.isascii() and ordinal.isdecimal():
                ordinal = int(ordinal)
            if (total is None or isinstance(ordinal, bool) or not isinstance(ordinal, int)
                    or ordinal < 0 or ordinal + 1 != total):
                return None
            return (_positive_id(data[child_key]),
                    _positive_id(data.get(f"{prefix}_round_run_id")) or int(run["id"]))
    if data.get("identity_run_id"):
        return _positive_id(data["identity_run_id"]), int(run["id"])
    return None


def attach_team_waiting_reason(items: list[dict], *, conn, run_rows: bool = False) -> None:
    """页内批量读取实际延期原因，终态和其他来源不沿用旧等待提示。"""
    by_run = {}
    for item in items:
        if item.get("source_system") != "team_management":
            continue
        item["waiting_reason"] = None
        if item.get("status") not in {"queued", "waiting"}:
            continue
        run_id = _positive_id(item.get("id" if run_rows else "last_run_id"))
        if run_id:
            by_run.setdefault(run_id, []).append(item)
    if not by_run:
        return
    selected = rows(conn, select(Run.id, Run.task_id, Run.status, Run.data).where(
        Run.id.in_(list(by_run)), Run.source_system == "team_management",
    ))
    pending = []
    for raw in selected:
        run = dict(raw)
        data = run.get("data")
        if not isinstance(data, Mapping) or run["status"] not in {"queued", "waiting"}:
            continue
        reason = data.get("last_requeue_reason")
        if reason not in _REASONS:
            continue
        for item in by_run[int(run["id"])]:
            item["waiting_reason"] = reason
        if reason == "waiting_child" and not data.get("identity_child"):
            reference = _summary_reference(run)
            if reference and reference[0]:
                pending.append((run, reference))
    if not pending:
        return
    children = rows(conn, select(Run.id, Run.data, Run.status, Run.result_summary, Task.parent_task_id).join(
        Task, Task.id == Run.task_id,
    ).where(Run.id.in_([reference[0] for _, reference in pending]),
            Run.source_system == "team_management", Task.source_system == "team_management"))
    children = {int(child["id"]): child for child in children}
    for run, (child_id, round_id) in pending:
        child = children.get(child_id)
        if not child or child["status"] not in common._TERMINAL_STATUSES:
            continue
        summary = child.get("result_summary") or {}
        if (child["status"] == "interrupted"
                or child["status"] == "attention_required" and (
                    summary.get("cause_code") == "worker_interrupted"
                    or summary.get("recovery_reason") == "worker_restart")
                or summary.get("manager_changed") is True):
            continue
        data = child.get("data") or {}
        if (child.get("parent_task_id") != run["task_id"]
                or _positive_id(data.get("coordinator_run_id")) != round_id):
            continue
        for item in by_run[int(run["id"])]:
            item["waiting_reason"] = "waiting_summary"
