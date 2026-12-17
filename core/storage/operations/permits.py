# -*- coding: utf-8 -*-
"""同一 schema 内业务执行许可的原子准入与所有者恢复。"""
from __future__ import annotations

import json
import hashlib
import os
import socket
import subprocess
import threading
import uuid
from contextlib import contextmanager
from collections.abc import Mapping
from types import MappingProxyType
from typing import Any

from psycopg.rows import dict_row

from core.storage import postgres
from core.storage.operations.permit_admission import (
    _capacity_reasons as _capacity_reasons,
    _record_request as _record_request,
    observe_waiting as observe_waiting,
    observe_waiting_many as observe_waiting_many,
    try_admit as try_admit,
)
from core.storage.operations.permit_release import (
    _cleanup_blocks_permit as _cleanup_blocks_permit,
    _local_settlement_releasable as _local_settlement_releasable,
    _ticket as _ticket,
    _ticket_liveness as _ticket_liveness,
    heartbeat as heartbeat,
    recover_execution_permits as recover_execution_permits,
    release as release,
)
from core.storage.operations.settlement_permit_handoff_batch import release_handoffs as release_handoffs
from core.storage.operations.permit_reads import (
    active_execution_ids as active_execution_ids,
    active_execution_keys as active_execution_keys,
    dispatch_cursor as dispatch_cursor,
    dispatch_usage as dispatch_usage,
    occupied as occupied,
    status_rows as status_rows,
    validate as validate,
    wait_details as wait_details,
)

_READY: set[tuple[int, str, str]] = set()
_READY_LOCK = threading.RLock()
_OWNER_CACHE: dict[int, dict[str, Any]] = {}
_OWNER_CACHE_PID = os.getpid()
_HOST_ID = f"{socket.gethostname()}:{uuid.getnode():012x}"
_LOCAL_EXITS: set[tuple[str, str]] = set()


def _settlement_domain():
    """Capture the admission database/schema identity once, before callback."""
    from core.operations.settlement_contracts import SettlementDomain

    from core.storage.operations.common import current_settlement_domain

    bound = current_settlement_domain()
    if bound is not None:
        return bound
    url = str(postgres.database_url() or "")
    operation_schema = str(os.getenv("OPERATION_TASK_DB_SCHEMA") or postgres.schema_name()).strip() or "public"
    permit_schema = str(postgres.schema_name())
    return SettlementDomain(
        database_url=url,
        operation_schema=operation_schema,
        permit_schema=permit_schema,
        domain_id=_domain_id(url, operation_schema, permit_schema),
    )


def _domain_id(url: str, operation_schema: str, permit_schema: str) -> str:
    identity = json.dumps([url, operation_schema, permit_schema], separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def _freeze_ticket(value):
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_ticket(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_ticket(item) for item in value)
    return value


def _participates_settlement(execution_key: str, task_type: str, metadata: Mapping[str, Any]) -> bool:
    """Only native operation runs and explicitly opted-in retry executions participate."""
    if bool(metadata.get("settlement_opt_in")):
        return True
    if str(execution_key).startswith("operation_run:"):
        return True
    return str(task_type) == "codex_retry" and str(execution_key).startswith("operation_")


def mark_execution_exited(permit_id: str, execution_id: str) -> None:
    _LOCAL_EXITS.add((str(permit_id), str(execution_id)))


def clear_execution_exit(permit_id: str, execution_id: str) -> None:
    _LOCAL_EXITS.discard((str(permit_id), str(execution_id)))


def admission_lock(conn, *, schema: str | None = None) -> None:
    """统一锁序的第一把锁；调用方不得先持业务行锁或配置写锁。"""
    if conn.autocommit:
        raise RuntimeError("并发准入必须使用数据库事务")
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                    (f"operation-execution-admission:{schema or postgres.schema_name()}",))


def _readiness_key():
    return os.getpid(), postgres.database_url(), postgres.schema_name()


def _reset_ready() -> None:
    """同名 schema 重建须显式重置；只失效当前进程、数据库及许可域。"""
    with _READY_LOCK:
        _READY.discard(_readiness_key())


def ensure_tables() -> None:
    key = _readiness_key()
    if key in _READY:
        return
    with _READY_LOCK:
        if key in _READY:
            return
        # 冷启动保留关系核验；同进程重建同名 schema 经统一 reset 失效缓存。
        postgres.ensure_schema()
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT to_regclass(%s)", (postgres.qualified("operation_execution_permits"),))
            exists = cur.fetchone()[0] is not None
            if key in _READY and exists:
                return
            admission_lock(conn)
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified('operation_execution_permits')} (
                permit_id TEXT PRIMARY KEY, execution_key TEXT NOT NULL,
                execution_id TEXT NOT NULL, run_id BIGINT, task_type TEXT NOT NULL,
                owner JSONB NOT NULL, state TEXT NOT NULL DEFAULT 'reserved',
                policy_revision BIGINT NOT NULL DEFAULT 0, metadata JSONB NOT NULL DEFAULT '{{}}',
                acquired_at TIMESTAMPTZ NOT NULL DEFAULT now(), heartbeat_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                released_at TIMESTAMPTZ, release_reason TEXT, verification_state TEXT NOT NULL DEFAULT 'alive'
            )""")
            cur.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS uq_execution_permits_active_key ON {postgres.qualified('operation_execution_permits')} (execution_key) WHERE released_at IS NULL")
            cur.execute(f"CREATE INDEX IF NOT EXISTS idx_execution_permits_active_run ON {postgres.qualified('operation_execution_permits')} (run_id) WHERE released_at IS NULL")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified('operation_execution_permit_scopes')} (
                permit_id TEXT NOT NULL REFERENCES {postgres.qualified('operation_execution_permits')}(permit_id),
                scope_kind TEXT NOT NULL, scope_key TEXT NOT NULL, units INTEGER NOT NULL DEFAULT 1 CHECK (units > 0),
                limit_snapshot INTEGER,
                PRIMARY KEY (permit_id, scope_kind, scope_key)
            )""")
            cur.execute(f"ALTER TABLE {postgres.qualified('operation_execution_permit_scopes')} ADD COLUMN IF NOT EXISTS limit_snapshot INTEGER")
            cur.execute(f"CREATE INDEX IF NOT EXISTS idx_execution_permit_scopes_capacity ON {postgres.qualified('operation_execution_permit_scopes')} (scope_kind, scope_key, permit_id)")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified('operation_execution_requests')} (
                execution_key TEXT PRIMARY KEY, task_type TEXT NOT NULL, batch_key TEXT NOT NULL DEFAULT '',
                observed_only BOOLEAN NOT NULL DEFAULT FALSE,
                scopes JSONB NOT NULL DEFAULT '[]', blocked_by JSONB NOT NULL DEFAULT '[]',
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(), seen_at TIMESTAMPTZ NOT NULL DEFAULT now()
            )""")
            cur.execute(f"ALTER TABLE {postgres.qualified('operation_execution_requests')} ADD COLUMN IF NOT EXISTS observed_only BOOLEAN NOT NULL DEFAULT FALSE")
            cur.execute(f"""CREATE TABLE IF NOT EXISTS {postgres.qualified('operation_execution_dispatch_cursor')} (
                id SMALLINT PRIMARY KEY CHECK (id=1), task_type TEXT NOT NULL DEFAULT '',
                batches JSONB NOT NULL DEFAULT '{{}}'
            )""")
            from sqlalchemy.dialects.postgresql import insert
            from core.storage.orm import runtime_access as entities
            from core.storage.orm.execution_entities import ExecutionDispatchCursor
            entities.change(conn, insert(ExecutionDispatchCursor).values(id=1).on_conflict_do_nothing())

        _READY.add(key)


def _process_start(pid: int) -> str | None:
    try:
        result = subprocess.run(["ps", "-p", str(int(pid)), "-o", "lstart="],
                                capture_output=True, text=True, timeout=2, check=False)
        return result.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _owner_cache_pid() -> int:
    """继承的 owner 不能证明 fork 子进程身份，即使后代复用祖先 PID。"""
    global _OWNER_CACHE_PID
    pid = os.getpid()
    if _OWNER_CACHE_PID != pid:
        _OWNER_CACHE.clear()
        _OWNER_CACHE_PID = pid
    return pid


def _owner_process_start(pid: int) -> str | None:
    """仅复用本进程已观测的启动身份；其它进程与未知身份每次实查。"""
    if pid == _owner_cache_pid():
        start = (_OWNER_CACHE.get(pid) or {}).get("process_start")
        if start:
            return start
    return _process_start(pid)


def current_owner() -> dict[str, Any]:
    pid = _owner_cache_pid()
    if pid not in _OWNER_CACHE:
        _OWNER_CACHE[pid] = {"host_id": _HOST_ID, "pid": pid,
                             "process_start": _process_start(pid), "instance_id": uuid.uuid4().hex}
    return dict(_OWNER_CACHE[pid])


def owner_liveness(owner: Mapping[str, Any]) -> str:
    """仅确认同主机进程身份；心跳超时与无权访问均不能证明退出。"""
    if owner.get("host_id") != _HOST_ID:
        return "unverified"
    try:
        pid = int(owner.get("pid") or 0)
        if pid <= 0:
            return "unverified"
        os.kill(pid, 0)
    except ProcessLookupError:
        return "exited"
    except (PermissionError, OSError, ValueError):
        return "unverified"
    start = _owner_process_start(pid)
    recorded = owner.get("process_start")
    if start and recorded and start != recorded:
        return "exited"
    if not start or not recorded:
        return "unverified"
    if pid == os.getpid() and owner.get("thread_id"):
        if not any(thread.ident == owner["thread_id"] and thread.is_alive() for thread in threading.enumerate()):
            return "exited"
    return "alive"


class _ClaimRejected(Exception):
    pass


class ClaimUnavailable(Exception):
    def __init__(self, code: str):
        self.code = str(code)
        super().__init__(self.code)


def _permit_table(schema: str | None = None) -> str:
    return f"{postgres.quote_identifier(schema or postgres.schema_name())}.{postgres.quote_identifier('operation_execution_permits')}"


@contextmanager
def admission_transaction():
    ensure_tables()
    with postgres.connect(row_factory=dict_row) as conn:
        admission_lock(conn)
        yield conn


def domain_scope():
    """公开部署域名称，不暴露连接地址。"""
    return postgres.schema_name()
