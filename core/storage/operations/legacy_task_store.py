# -*- coding: utf-8 -*-
"""PostgreSQL storage for account-operation task instances.

Only task state, stage events and redacted result summaries are stored here.
Passwords, access tokens, OTPs, mailbox bodies and credentialed proxy URLs are
never persisted.
"""
from __future__ import annotations

import json
import os
import re
import threading
import uuid
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any as Any
from typing import Iterable as Iterable

from core.operations import run_log as task_run_log
from core.operations.presentation import public_result_status as public_result_status
from core.storage.operations.result_projection import public_result_status_sql as public_result_status_sql
from core.operations.stages import normalize_step_state as normalize_step_state
from core.storage import postgres as postgres_store
from core.storage.operations.legacy_task_reads import (  # noqa: F401
    get_task,
    list_tasks,
)
from core.storage.operations.legacy_task_recovery import (  # noqa: F401
    recover_interrupted,
)
from core.storage.operations.legacy_task_writes import (  # noqa: F401
    _duration_ms,
    _refresh_batch,
    append_event,
    create_batch,
    create_task,
    finish_task,
    start_task,
)
from core.storage.records import advisory_xact_lock
from core.storage.task_query_context import task_read_connection as task_read_connection

_LOCK = threading.RLock()
_SCHEMA = str(
    os.getenv("ACCOUNT_TASK_DB_SCHEMA")
    or os.getenv("TURB_DB_SCHEMA")
    or "public"
).strip() or "public"
_READY_KEY = ""

_TERMINAL_STATUSES = {
    "success", "partial_success", "failed", "deactivated", "unsupported", "cancelled", "interrupted",
}
_SECRET_KEY_PARTS = ("password", "otp", "secret", "authorization", "cookie")
_PROXY_CREDENTIAL_RE = re.compile(r"(?P<scheme>https?://)[^/@\s]+@", re.IGNORECASE)
_PROXY_AUTH_RE = re.compile(r"(?<![\w/])[^\s:@/]+:[^\s@/]+@")
_PROXY_FOUR_PART_RE = re.compile(r"(?P<endpoint>(?:\d{1,3}\.){3}\d{1,3}:\d+):[^:\s]+:[^:\s]+")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{12,}\.[A-Za-z0-9_-]{8,}\b")
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _schema() -> str:
    if not _IDENTIFIER_RE.fullmatch(_SCHEMA):
        raise ValueError("ACCOUNT_TASK_DB_SCHEMA 不是合法 PostgreSQL schema 名称")
    return f'"{_SCHEMA}"'


def _table(name: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(name):
        raise ValueError("非法 PostgreSQL 表名")
    return f'{_schema()}."{name}"'


def _index(name: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(name):
        raise ValueError("非法 PostgreSQL 索引名")
    return f'"{name}"'


def _connect():
    from psycopg.rows import dict_row
    return postgres_store.connect(row_factory=dict_row)


def _sync_operation_task(task_id: int | None, *, diagnostic: Mapping[str, Any] | None = None) -> None:
    """迁移期兼容桥：账号任务旧投影更新后刷新统一任务中心。"""
    if not task_id:
        return
    # 旧账号任务测试会单独 monkeypatch _SCHEMA。两套模型不在同一 schema 时不能
    # 跨到 public 或其它测试 schema 写投影；正式运行时二者都是 public。
    if _SCHEMA != postgres_store.schema_name():
        return
    try:
        from core.storage.operations import projection as operation_projection

        operation_projection.sync_account_task(
            int(task_id), **({"diagnostic": diagnostic} if diagnostic is not None else {}),
        )
    except Exception:
        import logging

        logging.getLogger('core.operations.legacy_task_store').exception("同步统一任务中心失败：account_task_id=%s", task_id)


def init() -> None:
    global _READY_KEY
    if not postgres_store.enabled():
        raise RuntimeError("账号任务存储需要配置可用的 DATABASE_URL")
    ready_key = f"{postgres_store.database_url()}::{_SCHEMA}"
    with _LOCK:
        if _READY_KEY == ready_key:
            return
        batches = _table("account_action_batches")
        tasks = _table("account_action_tasks")
        events = _table("account_action_events")
        with _connect() as conn, conn.cursor() as cur:
            # 独立 Web 和 Worker 共用兼容表，先串行化 DDL，避免索引与列变更的锁升级互相阻塞。
            advisory_xact_lock(conn, f"legacy-account-task-schema:{_SCHEMA}")
            cur.execute(f"CREATE SCHEMA IF NOT EXISTS {_schema()}")
            cur.execute(f"SET LOCAL search_path TO {_schema()}, public")
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {batches} (
                    id TEXT PRIMARY KEY,
                    action_type TEXT NOT NULL,
                    trigger TEXT NOT NULL,
                    total_count INTEGER NOT NULL DEFAULT 0,
                    queued_count INTEGER NOT NULL DEFAULT 0,
                    running_count INTEGER NOT NULL DEFAULT 0,
                    success_count INTEGER NOT NULL DEFAULT 0,
                    failed_count INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    completed_at TEXT
                )
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {tasks} (
                    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                    task_uuid TEXT NOT NULL UNIQUE,
                    batch_id TEXT,
                    task_type TEXT NOT NULL,
                    account_id BIGINT,
                    email_snapshot TEXT NOT NULL DEFAULT '',
                    trigger TEXT NOT NULL,
                    status TEXT NOT NULL,
                    validation_method TEXT,
                    network_route TEXT,
                    proxy_mode TEXT,
                    proxy_provider TEXT,
                    proxy_region TEXT,
                    proxy_used TEXT,
                    result_summary JSONB,
                    error TEXT,
                    queued_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT,
                    duration_ms INTEGER,
                    log_file TEXT,
                    CONSTRAINT account_action_tasks_batch_fk FOREIGN KEY (batch_id)
                        REFERENCES {batches}(id)
                )
                """
            )
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {events} (
                    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                    task_id BIGINT NOT NULL,
                    created_at TEXT NOT NULL,
                    level TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    message TEXT NOT NULL,
                    detail JSONB,
                    event_type TEXT,
                    visibility TEXT NOT NULL DEFAULT 'timeline',
                    CONSTRAINT account_action_events_task_fk FOREIGN KEY (task_id)
                        REFERENCES {tasks}(id) ON DELETE CASCADE
                )
                """
            )
            cur.execute(f"CREATE INDEX IF NOT EXISTS {_index('idx_account_tasks_created')} ON {tasks}(id DESC)")
            cur.execute(f"CREATE INDEX IF NOT EXISTS {_index('idx_account_tasks_account')} ON {tasks}(account_id, id DESC)")
            cur.execute(f"CREATE INDEX IF NOT EXISTS {_index('idx_account_tasks_status')} ON {tasks}(status, id DESC)")
            cur.execute(f"CREATE INDEX IF NOT EXISTS {_index('idx_account_task_events_task')} ON {events}(task_id, id)")
            cur.execute(f"ALTER TABLE {tasks} ADD COLUMN IF NOT EXISTS log_file TEXT")
            cur.execute(f"ALTER TABLE {events} ADD COLUMN IF NOT EXISTS event_type TEXT")
            cur.execute(f"ALTER TABLE {events} ADD COLUMN IF NOT EXISTS visibility TEXT NOT NULL DEFAULT 'timeline'")
            # 历史账号任务没有日志路径时只补受控元数据；不回放旧任务，也不创建业务事件。
            cur.execute(f"SELECT id, task_uuid FROM {tasks} WHERE NULLIF(log_file, '') IS NULL")
            for row in cur.fetchall():
                task_uuid = str(row.get("task_uuid") or uuid.uuid4().hex)
                run_uuid = uuid.uuid5(uuid.NAMESPACE_URL, f"account-action-run:{task_uuid}").hex
                cur.execute(
                    f"UPDATE {tasks} SET log_file=%s WHERE id=%s AND NULLIF(log_file, '') IS NULL",
                    (task_run_log.build_path(task_uuid=task_uuid, run_no=1, run_uuid=run_uuid), int(row["id"])),
                )
        _READY_KEY = ready_key


def _now() -> str:
    # 这些兼容表仍用 text 保存时间。必须带上时区，否则统一任务中心把本机时间
    # 写入 TIMESTAMPTZ 时会按数据库会话的 UTC 解释，前端再转本地时间就会多加 8 小时。
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _redact_text(value: object, limit: int = 1000) -> str:
    text = str(value or "")
    text = _PROXY_CREDENTIAL_RE.sub(r"\g<scheme>***@", text)
    text = _JWT_RE.sub("[REDACTED_AT]", text)
    return text[:limit]


def _redact_proxy(value: object) -> str:
    text = _redact_text(value, 220)
    text = _PROXY_AUTH_RE.sub("***:***@", text)
    return _PROXY_FOUR_PART_RE.sub(r"\g<endpoint>:***:***", text)


def _scrub(value: Any, depth: int = 0) -> Any:
    if depth > 4:
        return "[truncated]"
    if isinstance(value, dict):
        out = {}
        for raw_key, raw_value in list(value.items())[:80]:
            key = str(raw_key)
            lowered = key.lower()
            if (
                any(part in lowered for part in _SECRET_KEY_PARTS)
                or lowered in {"token", "access_token", "refresh_token", "id_token"}
                or lowered.endswith("_access_token")
                or lowered.endswith("_refresh_token")
            ):
                continue
            if lowered in {"proxy", "proxy_url", "proxy_used"}:
                out[key[:80]] = _redact_proxy(raw_value)
                continue
            out[key[:80]] = _scrub(raw_value, depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return [_scrub(item, depth + 1) for item in list(value)[:80]]
    if isinstance(value, (str, bytes)):
        return _redact_text(value, 1000)
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return _redact_text(value, 300)


def _json(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(_scrub(value), ensure_ascii=False, separators=(",", ":"))


def _decode_json(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return None


def _decode_row(row: dict | None) -> dict | None:
    if row is None:
        return None
    item = dict(row)
    for key in ("result_summary", "detail"):
        if key in item:
            item[key] = _decode_json(item[key])
    return item
