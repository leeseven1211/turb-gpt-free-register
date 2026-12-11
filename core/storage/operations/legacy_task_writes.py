"""旧账号任务受理、步骤事件与终态写入。"""
from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any


def create_batch(*, action_type: str, trigger: str, total_count: int) -> str:
    from core.storage.operations import legacy_task_store as legacy

    legacy.init()
    batch_id = legacy.uuid.uuid4().hex
    with legacy._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {legacy._table('account_action_batches')} "
            "(id, action_type, trigger, total_count, created_at) VALUES (%s, %s, %s, %s, %s)",
            (batch_id, str(action_type), str(trigger), max(0, int(total_count)), legacy._now()),
        )
    return batch_id


def create_task(*, task_type: str, account_id: int | None, email: str, trigger: str, batch_id: str | None = None) -> int:
    from core.storage.operations import legacy_task_store as legacy

    legacy.init()
    now = legacy._now()
    task_uuid = legacy.uuid.uuid4().hex
    run_uuid = legacy.uuid.uuid5(legacy.uuid.NAMESPACE_URL, f"account-action-run:{task_uuid}").hex
    log_file = legacy.task_run_log.build_path(task_uuid=task_uuid, run_no=1, run_uuid=run_uuid)
    tasks = legacy._table("account_action_tasks")
    events = legacy._table("account_action_events")
    with legacy._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"INSERT INTO {tasks} (task_uuid, batch_id, task_type, account_id, email_snapshot, trigger, status, queued_at, log_file) "
            "VALUES (%s, %s, %s, %s, %s, %s, 'queued', %s, %s) RETURNING id",
            (task_uuid, batch_id, str(task_type or "unknown")[:60],
             int(account_id) if account_id is not None else None, str(email or "")[:320],
             str(trigger or "manual")[:80], now, log_file),
        )
        task_id = int(cur.fetchone()["id"])
        cur.execute(
            f"INSERT INTO {events} (task_id, created_at, level, stage, message, detail, event_type) "
            "VALUES (%s, %s, 'INFO', 'queued', %s, '{}'::jsonb, 'run.queued') RETURNING id",
            (task_id, now, "任务已加入队列"),
        )
        source_event_id = int(cur.fetchone()["id"])
        legacy._refresh_batch(cur, batch_id)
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
    legacy._sync_operation_task(task_id)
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
        cur.execute(f"SELECT log_file FROM {legacy._table('account_action_tasks')} WHERE id=%s", (int(task_id),))
        task = cur.fetchone()
        if task is None:
            return
        cur.execute(
            f"INSERT INTO {legacy._table('account_action_events')} "
            "(task_id, created_at, level, stage, message, detail, event_type, visibility) "
            "VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s) RETURNING id",
            (int(task_id), legacy._now(), level_value, str(stage or "event")[:80],
             legacy._redact_text(message, 1200), legacy._json(clean_detail), event_type_value[:120], visibility_value),
        )
        source_event_id = int(cur.fetchone()["id"])
        log_file = task.get("log_file")
    event_uuid = legacy.uuid.uuid5(legacy.uuid.NAMESPACE_URL, f"turb-console:event:account_action_events:{source_event_id}").hex
    legacy.task_run_log.append(
        log_file, level=level_value, message=message, task_id=int(task_id),
        stage=str(stage or "event"), event_type=event_type_value, fields=clean_detail,
        event_uuid=event_uuid,
        source_event_id=source_event_id, source_system="account_action_events",
    )
    legacy._sync_operation_task(int(task_id))
    return {"event_uuid": event_uuid} if return_event_ref else None


def start_task(task_id: int | None, *, message: str = "开始执行") -> None:
    from core.storage.operations import legacy_task_store as legacy

    if not task_id:
        return
    legacy.init()
    now = legacy._now()
    tasks = legacy._table("account_action_tasks")
    events = legacy._table("account_action_events")
    with legacy._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT batch_id, log_file FROM {tasks} WHERE id=%s", (int(task_id),))
        row = cur.fetchone()
        if row is None:
            return
        cur.execute(f"UPDATE {tasks} SET status='running', started_at=%s WHERE id=%s", (now, int(task_id)))
        cur.execute(
            f"INSERT INTO {events} (task_id, created_at, level, stage, message, detail, event_type) "
            "VALUES (%s, %s, 'INFO', 'queued', %s, '{}'::jsonb, 'run.running') RETURNING id",
            (int(task_id), now, legacy._redact_text(message, 1200)),
        )
        source_event_id = int(cur.fetchone()["id"])
        legacy._refresh_batch(cur, row["batch_id"])
        log_file = row.get("log_file")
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
    legacy._sync_operation_task(int(task_id))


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
    final_status = str(status or "failed").lower()
    if final_status not in legacy._TERMINAL_STATUSES:
        final_status = "failed"
    now = legacy._now()
    route = legacy._scrub(route or {})
    tasks = legacy._table("account_action_tasks")
    events = legacy._table("account_action_events")
    with legacy._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT batch_id, started_at, log_file FROM {tasks} WHERE id=%s", (int(task_id),))
        row = cur.fetchone()
        if row is None:
            return
        cur.execute(
            f"UPDATE {tasks} SET status=%s, validation_method=%s, network_route=%s, proxy_mode=%s, "
            "proxy_provider=%s, proxy_region=%s, proxy_used=%s, result_summary=%s::jsonb, error=%s, "
            "finished_at=%s, duration_ms=%s WHERE id=%s",
            (final_status, str(validation_method or "")[:80] or None,
             str(route.get("network_route") or "")[:80] or None,
             str(route.get("proxy_mode") or "")[:80] or None,
             str(route.get("proxy_provider") or "")[:80] or None,
             str(route.get("proxy_region") or "")[:80] or None,
             legacy._redact_proxy(route.get("proxy_used")) or None, legacy._json(result_summary),
             legacy._redact_text(error, 1200) or None, now,
             legacy._duration_ms(row["started_at"], now), int(task_id)),
        )
        cur.execute(
            f"INSERT INTO {events} (task_id, created_at, level, stage, message, detail, event_type) "
            "VALUES (%s, %s, %s, 'complete', %s, %s::jsonb, %s) RETURNING id",
            (int(task_id), now, "ERROR" if final_status in {"failed", "interrupted"} else "INFO",
             legacy._redact_text(message, 1200), legacy._json(result_summary), f"run.{final_status}"),
        )
        source_event_id = int(cur.fetchone()["id"])
        legacy._refresh_batch(cur, row["batch_id"])
        log_file = row.get("log_file")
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
    legacy._sync_operation_task(int(task_id), **({"diagnostic": diagnostic} if diagnostic is not None else {}))


def _refresh_batch(cur, batch_id: str | None) -> None:
    from core.storage.operations import legacy_task_store as legacy

    if not batch_id:
        return
    cur.execute(
        f"SELECT status, COUNT(*) AS n FROM {legacy._table('account_action_tasks')} WHERE batch_id=%s GROUP BY status",
        (batch_id,),
    )
    counts = {str(row["status"]): int(row["n"]) for row in cur.fetchall()}
    queued = counts.get("queued", 0)
    running = counts.get("running", 0)
    success = counts.get("success", 0)
    failed = sum(counts.get(key, 0) for key in ("failed", "deactivated", "unsupported", "cancelled", "interrupted"))
    partial = counts.get("partial_success", 0)
    completed_at = legacy._now() if queued == 0 and running == 0 and (success + partial + failed) > 0 else None
    cur.execute(
        f"UPDATE {legacy._table('account_action_batches')} SET queued_count=%s, running_count=%s, "
        "success_count=%s, failed_count=%s, completed_at=%s WHERE id=%s",
        (queued, running, success, failed, completed_at, batch_id),
    )
