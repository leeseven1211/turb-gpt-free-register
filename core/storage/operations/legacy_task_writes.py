"""旧账号任务受理、步骤事件与终态写入。"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any
from sqlalchemy import func, select
from core.storage.orm import legacy_task_entities as orm
from core.storage.operations.account_projection_pending import prepare


def _queue_task(conn, task_id: int) -> int | None:
    from core.storage.operations import legacy_task_store as legacy
    from core.storage.operations.projection_account import _enqueue_account_source

    if legacy._SCHEMA != legacy.postgres_store.schema_name():
        return None
    return _enqueue_account_source(conn, kind="legacy_task", source_id=task_id)


def _publish_task(task_id: int, pending_id: int | None, *, diagnostic=None) -> None:
    from core.storage.operations import legacy_task_store as legacy
    from core.storage.operations.projection_account import _ack_account_source

    options = {"diagnostic": diagnostic} if diagnostic is not None else {}
    if legacy._sync_operation_task(int(task_id), **options) and pending_id is not None:
        try:
            _ack_account_source(pending_id)
        except Exception:
            import logging

            logging.getLogger(__name__).exception("旧任务投影待办确认失败，任务 %s", task_id)


def create_task(*, task_type: str, account_id: int | None, email: str, trigger: str, batch_id: str | None = None) -> int:
    from core.storage.operations import legacy_task_store as legacy

    legacy.init()
    prepare(legacy_schema=legacy._SCHEMA)
    now = legacy._now()
    task_uuid = legacy.uuid.uuid4().hex
    run_uuid = legacy.uuid.uuid5(legacy.uuid.NAMESPACE_URL, f"account-action-run:{task_uuid}").hex
    log_file = legacy.task_run_log.build_path(task_uuid=task_uuid, run_no=1, run_uuid=run_uuid)
    with legacy._connect() as conn, conn.cursor() as cur:
        task_id = int(orm.add(conn, orm.LegacyTask, {
            "task_uuid": task_uuid, "batch_id": batch_id, "task_type": str(task_type or "unknown")[:60],
            "account_id": int(account_id) if account_id is not None else None,
            "email_snapshot": str(email or "")[:320], "trigger": str(trigger or "manual")[:80],
            "status": "queued", "queued_at": now, "log_file": log_file,
        }))
        source_event_id = int(orm.add(conn, orm.LegacyEvent, {
            "task_id": task_id, "created_at": now, "level": "INFO", "stage": "queued",
            "message": "任务已加入队列", "detail": {}, "event_type": "run.queued",
        }))
        legacy._refresh_batch(cur, batch_id)
        pending_id = _queue_task(conn, task_id)
    legacy.task_run_log.append(
        log_file, level="INFO", message="任务已加入队列", task_id=task_id,
        stage="queued", event_type="run.queued", created_at=now,
        event_uuid=legacy.uuid.uuid5(
            legacy.uuid.NAMESPACE_URL,
            f"turb-console:event:account_action_events:{source_event_id}",
        ).hex,
        source_event_id=source_event_id,
        source_system="account_action_events",
    )
    _publish_task(task_id, pending_id)
    return task_id


def append_event(
    task_id: int | None,
    *,
    stage: str,
    message: str,
    level: str = "INFO",
    detail: dict | None = None,
    state: str | None = None,
    event_type: str | None = None,
    visibility: str = "timeline",
    return_event_ref: bool = False,
) -> dict[str, str] | None:
    """写入脱敏事件；流程节点必须用 ``state`` 明确表达五态。"""
    from core.storage.operations import legacy_task_store as legacy

    if not task_id:
        return
    legacy.init()
    prepare(legacy_schema=legacy._SCHEMA)
    clean_detail = dict(detail or {})
    normalized_state = None
    if state is not None:
        normalized_state = legacy.normalize_step_state(state)
        if normalized_state is None:
            raise ValueError(f"不支持的任务步骤状态: {state!r}")
        clean_detail["step_state"] = normalized_state
    level_value = str(level or "INFO").upper()[:16]
    event_type_value = str(event_type or "").strip()
    if not event_type_value:
        event_type_value = (
            f"stage.{normalized_state}"
            if normalized_state is not None
            else "note.error" if level_value == "ERROR"
            else "note.warning" if level_value == "WARNING"
            else "note.info"
        )
    visibility_value = str(visibility or "timeline").strip().lower()
    if visibility_value not in {"summary", "timeline", "debug"}:
        visibility_value = "timeline"
    with legacy._connect() as conn, conn.cursor() as cur:
        tasks = orm.read(conn, orm.LegacyTask, orm.LegacyTask.id == int(task_id), fields=[orm.LegacyTask.log_file])
        if not tasks:
            return
        task = tasks[0]
        source_event_id = int(orm.add(conn, orm.LegacyEvent, {
            "task_id": int(task_id), "created_at": legacy._now(), "level": level_value,
            "stage": str(stage or "event")[:80], "message": legacy._redact_text(message, 1200),
            "detail": legacy._decode_json(legacy._json(clean_detail)),
            "event_type": event_type_value[:120], "visibility": visibility_value,
        }))
        log_file = task.get("log_file")
        pending_id = _queue_task(conn, int(task_id))
    event_uuid = legacy.uuid.uuid5(legacy.uuid.NAMESPACE_URL, f"turb-console:event:account_action_events:{source_event_id}").hex
    legacy.task_run_log.append(
        log_file, level=level_value, message=message, task_id=int(task_id),
        stage=str(stage or "event"), event_type=event_type_value, fields=clean_detail,
        event_uuid=event_uuid,
        source_event_id=source_event_id, source_system="account_action_events",
    )
    _publish_task(int(task_id), pending_id)
    return {"event_uuid": event_uuid} if return_event_ref else None


def start_task(task_id: int | None, *, message: str = "开始执行") -> None:
    from core.storage.operations import legacy_task_store as legacy

    if not task_id:
        return
    legacy.init()
    prepare(legacy_schema=legacy._SCHEMA)
    now = legacy._now()
    with legacy._connect() as conn, conn.cursor() as cur:
        found = orm.read(conn, orm.LegacyTask, orm.LegacyTask.id == int(task_id),
                         fields=[orm.LegacyTask.batch_id, orm.LegacyTask.log_file])
        if not found:
            return
        row = found[0]
        orm.change(conn, orm.LegacyTask, {"status": "running", "started_at": now}, orm.LegacyTask.id == int(task_id))
        source_event_id = int(orm.add(conn, orm.LegacyEvent, {
            "task_id": int(task_id), "created_at": now, "level": "INFO", "stage": "queued",
            "message": legacy._redact_text(message, 1200), "detail": {}, "event_type": "run.running",
        }))
        legacy._refresh_batch(cur, row["batch_id"])
        log_file = row.get("log_file")
        pending_id = _queue_task(conn, int(task_id))
    legacy.task_run_log.append(
        log_file, level="INFO", message=message, task_id=int(task_id),
        stage="queued", event_type="run.running", created_at=now,
        event_uuid=legacy.uuid.uuid5(
            legacy.uuid.NAMESPACE_URL,
            f"turb-console:event:account_action_events:{source_event_id}",
        ).hex,
        source_event_id=source_event_id,
        source_system="account_action_events",
    )
    _publish_task(int(task_id), pending_id)


def _duration_ms(started_at: str | None, finished_at: str) -> int | None:
    if not started_at:
        return None
    try:
        return max(0, int((datetime.fromisoformat(finished_at) - datetime.fromisoformat(started_at)).total_seconds() * 1000))
    except (TypeError, ValueError):
        return None


def finish_task(task_id: int | None, *, status: str, message: str, error: str | None = None,
                result_summary: dict | None = None, route: dict | None = None,
                validation_method: str | None = None, diagnostic: Mapping[str, Any] | None = None) -> None:
    from core.storage.operations import legacy_task_store as legacy

    if not task_id:
        return
    legacy.init()
    prepare(legacy_schema=legacy._SCHEMA)
    final_status = str(status or "failed").lower()
    if final_status not in legacy._TERMINAL_STATUSES:
        final_status = "failed"
    now = legacy._now()
    route = legacy._scrub(route or {})
    with legacy._connect() as conn, conn.cursor() as cur:
        found = orm.read(conn, orm.LegacyTask, orm.LegacyTask.id == int(task_id),
                         fields=[orm.LegacyTask.batch_id, orm.LegacyTask.started_at, orm.LegacyTask.log_file])
        if not found:
            return
        row = found[0]
        orm.change(conn, orm.LegacyTask, {
            "status": final_status, "validation_method": str(validation_method or "")[:80] or None,
            "network_route": str(route.get("network_route") or "")[:80] or None,
            "proxy_mode": str(route.get("proxy_mode") or "")[:80] or None,
            "proxy_provider": str(route.get("proxy_provider") or "")[:80] or None,
            "proxy_region": str(route.get("proxy_region") or "")[:80] or None,
            "proxy_used": legacy._redact_proxy(route.get("proxy_used")) or None,
            "result_summary": legacy._decode_json(legacy._json(result_summary)),
            "error": legacy._redact_text(error, 1200) or None, "finished_at": now,
            "duration_ms": legacy._duration_ms(row["started_at"], now),
        }, orm.LegacyTask.id == int(task_id))
        source_event_id = int(orm.add(conn, orm.LegacyEvent, {
            "task_id": int(task_id), "created_at": now,
            "level": "ERROR" if final_status in {"failed", "interrupted"} else "INFO", "stage": "complete",
            "message": legacy._redact_text(message, 1200),
            "detail": legacy._decode_json(legacy._json(result_summary)), "event_type": f"run.{final_status}",
        }))
        legacy._refresh_batch(cur, row["batch_id"])
        log_file = row.get("log_file")
        pending_id = _queue_task(conn, int(task_id))
    legacy.task_run_log.append(
        log_file,
        level="ERROR" if final_status in {"failed", "interrupted"} else "INFO",
        message=message,
        task_id=int(task_id),
        stage="complete",
        event_type=f"run.{final_status}",
        fields=result_summary or {},
        created_at=now,
        event_uuid=legacy.uuid.uuid5(
            legacy.uuid.NAMESPACE_URL,
            f"turb-console:event:account_action_events:{source_event_id}",
        ).hex,
        source_event_id=source_event_id,
        source_system="account_action_events",
    )
    _publish_task(int(task_id), pending_id, diagnostic=diagnostic)


def _refresh_batch(cur, batch_id: str | None) -> None:
    from core.storage.operations import legacy_task_store as legacy

    if not batch_id:
        return
    with orm.legacy_session(cur.connection) as session:
        values = session.execute(select(orm.LegacyTask.status, func.count().label("n")).where(
            orm.LegacyTask.batch_id == batch_id,
        ).group_by(orm.LegacyTask.status)).mappings()
        counts = {str(row["status"]): int(row["n"]) for row in values}
    queued = counts.get("queued", 0)
    running = counts.get("running", 0)
    success = counts.get("success", 0)
    failed = sum(counts.get(key, 0) for key in ("failed", "deactivated", "unsupported", "cancelled", "interrupted"))
    partial = counts.get("partial_success", 0)
    completed_at = legacy._now() if queued == 0 and running == 0 and (success + partial + failed) > 0 else None
    orm.change(cur.connection, orm.LegacyBatch, {
        "queued_count": queued, "running_count": running, "success_count": success,
        "failed_count": failed, "completed_at": completed_at,
    }, orm.LegacyBatch.id == batch_id)
