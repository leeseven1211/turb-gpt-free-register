"""托管 Run 的精确关联与事实事务钩子；普通操作保持原执行路径。"""
from __future__ import annotations

from collections.abc import Mapping
from contextlib import contextmanager

from core.storage.operations import bulk_execution
from core.storage.operations.bulk_fact_work import bulk_fact_work


def attach_context(conn, items, *, run_rows: bool = False) -> None:
    """当前页一次集合关联具体Run，旧列表无需逐条访问批次历史。"""
    from core.storage.task_queries import readonly_task_query

    initialized = bulk_execution.schema_initialized()
    if not initialized and not readonly_task_query():
        return
    ids = {int(item.get("id" if run_rows else "last_run_id") or 0) for item in items}
    ids.discard(0)
    if not ids:
        return
    found = bulk_fact_work(conn).managed_links(ids, initialized=initialized)
    for item in items:
        row = found.get(int(item.get("id" if run_rows else "last_run_id") or 0))
        if row:
            item.update(bulk_batch_id=str(row["batch_id"]), bulk_round_id=str(row["round_id"]),
                        bulk_target_id=str(row["canonical_target_id"]))


def managed_identity(conn, run_id: int) -> int | None:
    return bulk_fact_work(conn).managed_identity(run_id)


def lock_run(conn, run_id: int, *, claim: bool = False):
    """必须在取得账号、Task、Run 行锁之前调用。"""
    if not managed_identity(conn, run_id):
        return None
    return bulk_fact_work(conn).lock_run(run_id, claim=claim, identified=True)


@contextmanager
def fact_update(conn, run_id: int, *, claim: bool = False, emit: bool = True):
    managed = lock_run(conn, run_id, claim=claim)
    yield managed
    if emit:
        changed(conn, managed)


def changed(conn, managed, *, event_kind: str = "fact_changed") -> None:
    if managed:
        bulk_fact_work(conn).changed(int(managed.get("target_round_id") or managed["id"]), event_kind=event_kind)


def cancellation_changed(previous: Mapping, *, status: str, reason: str) -> bool:
    """单条和集合取消均保留首次申请时间，重复心跳与审计事件不改变目标结果。"""
    return (previous["status"] != status or previous.get("cancel_requested_at") is None
            or previous.get("cancel_reason") != reason)


def release_cancelled_refresh(conn, run: Mapping) -> None:
    """排队受管AT取消后，仅释放同一排队时间的账号投影，不触碰更新的执行。"""
    data = run.get("data") if isinstance(run.get("data"), Mapping) else {}
    queued_at = data.get("live_check_queued_at")
    if (not data.get("bulk_target_round_id") or data.get("force_refresh") is not True or not queued_at
            or run.get("status") != "cancelled" or run.get("started_at") or data.get("remote_intent")):
        return
    from datetime import datetime, timezone

    bulk_fact_work(conn).release_queued_refresh(int(run["account_id"]), str(queued_at),
                                         datetime.now(timezone.utc).isoformat())


def source_run_for_creation(*, account_id: int | None, data: Mapping | None) -> int | None:
    """仅同账号当前执行的受管链可传播上下文，不凭时间或邮箱猜归属。"""
    from core.operations.concurrency import current_execution
    execution = current_execution()
    if execution is None:
        return None
    run = execution.claimed_run
    run_data = run.get("data") if isinstance(run.get("data"), Mapping) else {}
    if not run_data.get("bulk_target_round_id") or int(run.get("account_id") or 0) != int(account_id or 0):
        return None
    if data and data.get("bulk_target_round_id") and int(data["bulk_target_round_id"]) != int(run_data["bulk_target_round_id"]):
        return None
    return int(run["id"])


def retry_managed(task: Mapping) -> dict | None:
    """旧手动入口转为新轮次，自动依赖续接不调用此入口。"""
    data = task.get("data") if isinstance(task.get("data"), Mapping) else {}
    if not data.get("bulk_target_round_id"):
        return None
    from core.bulk_operations.service import retry_managed_task
    return retry_managed_task(int(task["id"]))


def repair_pending_handoffs(*, limit: int = 50) -> int:
    """从已提交父Run补登记handoff，不重建子任务，也不发送业务请求。"""
    from core.storage.operations import store

    if not bulk_execution.schema_initialized():
        return 0
    rows = bulk_execution.read_handoffs_pending_repair(limit=limit)
    restored = 0
    for row in rows:
        summary = dict(row.get("result_summary") or {})
        handoff = summary.get("completion_handoff") or {}
        child_system, child_id = handoff.get("child_source_system"), handoff.get("child_source_id")
        if not child_system or not child_id:
            continue
        dependency = store.register_task_dependency(
            parent_source_system=row["source_system"], parent_source_id=str(row["task_id"]),
            child_source_system=str(child_system), child_source_id=str(child_id), dependency_type="account_completion",
            payload={"parent_run_id": row["id"], "account_id": row["account_id"], "email": row["email_snapshot"],
                     "task_trigger": "manual_bulk", "remaining_steps": list(handoff.get("remaining_steps") or []),
                     "settings": dict(row.get("config_snapshot") or {}), "result_summary": summary})
        if dependency.get("status") == "ready":
            from core.operations import task_gateway
            task_gateway.notify_dependency_ready(dependency)
        restored += 1
    return restored


@contextmanager
def dependency_update(conn, *, dependency_id: int | None = None, payload: Mapping | None = None):
    if payload is None and dependency_id is not None:
        payload = bulk_fact_work(conn).dependency_payload(dependency_id)
    source_run = int((payload or {}).get("parent_run_id") or 0)
    if source_run:
        with fact_update(conn, source_run) as managed:
            yield managed
    else:
        yield None


def inherit(conn, run_id: int, *, source_run_id: int | None, step_key: str | None = None, parent_task_id: int | None = None):
    """新归属的创建方在同一事务中发布一次通知，复用既有归属时不发布。"""
    return bulk_fact_work(conn).inherit(run_id, source_run_id=source_run_id,
                                        step_key=step_key, parent_task_id=parent_task_id)
