# -*- coding: utf-8 -*-
"""PostgreSQL-backed storage for JSON-compatible application collections.

PostgreSQL 是唯一事实来源，没有"纯文件模式"回退：DATABASE_URL 缺失或连不上时
调用方应当直接失败，而不是静默改用兼容文件——静默降级会让数据在两份副本之间分叉。
现存的 text/JSON 文件只是兼容导出，以及首次导入时的种子。

所有表都限定在 `TURB_DB_SCHEMA`（默认 public）下，测试通过指向临时 schema 隔离。
"""
from __future__ import annotations

import atexit
import json
import logging
import os
import re
import sys
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from typing import Any

from core.runtime.request_timing import current_request_timing

logger = logging.getLogger('core.postgres_store')
_LOCK = threading.RLock()
_SCHEMA_READY_KEY = ""
_CACHE: dict[str, tuple[float, Any]] = {}
_CACHE_TTL_SECONDS = 1.0
_IDENTIFIER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_SCOPED_DOMAIN = ContextVar("postgres_captured_domain", default=None)
_SCOPED_DEADLINE = ContextVar("postgres_settlement_deadline", default=None)


def database_url() -> str:
    domain = _SCOPED_DOMAIN.get()
    if domain is not None:
        from core.storage.database_identity import resolve_database
        return str(resolve_database(domain.database_url))
    # 在读取 env 的唯一入口收口加载 .env：`ensure_loaded()` 有 _LOADED 标记，重复
    # 调用几乎无成本。否则每个调用方都得记得"先 import config 再用存储层"。
    try:
        from config.env_loader import ensure_loaded
        ensure_loaded()
    except Exception:
        pass
    return str(os.getenv("DATABASE_URL") or "").strip()


def enabled() -> bool:
    return bool(database_url())


# 生产库名单。默认拒绝连接，生产环境必须在自己的 .env 里显式声明
# TURB_ALLOW_PRODUCTION_DB=1 才放行。
#
# 为什么是"默认拒绝"而不是"默认允许"：这条护栏的由来是一次真实事故——未完成的
# 存储层代码被线上服务加载，把 361 条注册任务写成了 5 条。默认拒绝意味着任何新
# 建的 worktree、新 clone、临时脚本天然连不上生产库，忘记配置的后果是启动报错，
# 而不是悄悄写坏真实数据。
_PRODUCTION_DATABASES = {"turb_console"}


from core.storage.postgres_guards import (
    _database_name,
    _guard_production_database,
    _guard_production_schema,
)


def schema_name() -> str:
    """当前 PostgreSQL schema。测试通过 TURB_DB_SCHEMA 指向临时 schema 做隔离。"""
    domain = _SCOPED_DOMAIN.get()
    if domain is not None:
        return str(domain.permit_schema)
    return str(os.getenv("TURB_DB_SCHEMA") or "public").strip() or "public"


def quote_identifier(name: str) -> str:
    if not _IDENTIFIER_RE.fullmatch(name):
        raise ValueError(f"非法 PostgreSQL 标识符: {name!r}")
    return f'"{name}"'


def qualified(table: str) -> str:
    """把表名限定到当前 schema，供本模块与 record_store 共用。"""
    return f"{quote_identifier(schema_name())}.{quote_identifier(table)}"


def require_ready() -> None:
    """启动自检：DATABASE_URL 缺失或库连不上就直接终止进程。

    本项目不再支持纯文件模式。让它在启动时响亮失败，好过运行中静默把数据写丢。
    """
    url = database_url()
    if not url:
        raise SystemExit(
            "DATABASE_URL 未配置。本项目以 PostgreSQL 为唯一主存储，不再支持纯文件模式。\n"
            "请先启动共享实例并在 .env 配置 DATABASE_URL：\n"
            "  /Users/lihongwei/code/personal/shared-services/postgres/postgres.sh start"
        )
    try:
        ensure_schema()
    except Exception as exc:
        raise SystemExit(f"PostgreSQL 不可用（{type(exc).__name__}: {exc}）；请检查 DATABASE_URL 与共享实例状态") from exc


_POOLS: dict[tuple, Any] = {}
_POOL_LOCK = threading.RLock()
_SLOW_CHECKOUT_SECONDS = 0.25
_SQL_WAIT_ERRORS = {
    "40P01": "db_deadlock",
    "55P03": "db_lock_unavailable",
    "57014": "db_query_cancelled",
}


from core.storage.postgres_connections import (
    _pool_for,
    _log_connection_delay,
    _observed_pool_connection,
    _deadline_connection,
    _DeadlineConnection,
    _DeadlineCursor,
    _apply_deadline,
    close_pools,
)


def connect(url: str | None = None, *, deadline: float | None = None, **kwargs):
    """从连接池借一条连接。用法与 psycopg.connect 相同：`with connect() as conn:`。

    退出 with 时连接归还池子而不是关闭。
    """
    inherited = _SCOPED_DEADLINE.get()
    if inherited is not None:
        deadline = min(float(deadline), float(inherited)) if deadline is not None else float(inherited)
    if deadline is not None and deadline <= time.monotonic():
        raise TimeoutError("数据库结算截止时间已到")
    try:
        import psycopg  # noqa: F401  确保驱动存在，错误信息更直白
        import psycopg_pool  # noqa: F401
    except ImportError as exc:  # pragma: no cover - only possible in incomplete installs
        raise RuntimeError("已配置 DATABASE_URL，但缺少 psycopg/psycopg_pool；请重新安装 requirements.txt") from exc
    from core.storage.database_identity import resolve_database
    target = str(resolve_database(url) or database_url()).strip()
    if not target:
        raise RuntimeError("DATABASE_URL 未配置")
    # 挂在唯一的连接出口上：任何代码路径都绕不过这道检查
    _guard_production_database(target)
    pool = _pool_for(target, kwargs)
    if deadline is None:
        return _observed_pool_connection(pool)
    return _deadline_connection(pool, deadline)


def connect_dedicated(url: str | None = None):
    """Open an owner-held session; caller closes it, never returns it to a pool.

    Session advisory ownership cannot survive a pooled connection checkout.
    Preserve the ordinary database/environment guards and the test schema guard;
    the bounded statement/network settings complement the owner's watchdog.
    """
    from core.storage.database_identity import resolve_database
    target = str(resolve_database(url) or database_url()).strip()
    if not target:
        raise RuntimeError("DATABASE_URL 未配置")
    _guard_production_database(target)
    _guard_production_schema()
    try:
        import psycopg
    except ImportError as exc:  # pragma: no cover - incomplete installation
        raise RuntimeError("缺少 psycopg；请重新安装 requirements.txt") from exc
    return psycopg.connect(
        target, autocommit=True, connect_timeout=5,
        application_name="turb-execution-owner",
        options="-c statement_timeout=2000 -c idle_in_transaction_session_timeout=2000",
        keepalives=1, keepalives_idle=5, keepalives_interval=1, keepalives_count=2,
        tcp_user_timeout=5000,
    )


def _connect():
    return connect()


def ensure_collection_schema(conn) -> None:
    """Create the namespace and shared collections in the caller's transaction."""
    _guard_production_schema()
    schema = schema_name()
    table = qualified("app_collections")
    with conn.cursor() as cur:
        cur.execute("SELECT 1 WHERE to_regclass(%s) IS NOT NULL", (table,))
        if cur.fetchone() is not None:
            return
        # Serialize competing first installs, including a standalone collections writer.
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"collections-schema:{schema}",))
        cur.execute(f"CREATE SCHEMA IF NOT EXISTS {quote_identifier(schema)}")
        cur.execute(f"""CREATE TABLE IF NOT EXISTS {table} (
            name text PRIMARY KEY,
            payload jsonb NOT NULL,
            updated_at timestamptz NOT NULL DEFAULT now()
        )""")


def ensure_schema() -> None:
    global _SCHEMA_READY_KEY
    url = database_url()
    if not url:
        raise RuntimeError("DATABASE_URL 未配置")
    _guard_production_schema()
    ready_key = f"{url}::{schema_name()}"
    with _LOCK:
        if _SCHEMA_READY_KEY == ready_key:
            return
        with _connect() as conn:
            ensure_collection_schema(conn)
        _SCHEMA_READY_KEY = ready_key


def _cache_key(name: str) -> str:
    return f"{schema_name()}::{name}"


def load_collection(name: str) -> tuple[bool, Any]:
    from core.storage.task_query_context import readonly_task_query

    if not readonly_task_query():
        ensure_schema()
    key = _cache_key(name)
    with _LOCK:
        cached = _CACHE.get(key)
        if cached and time.monotonic() - cached[0] <= _CACHE_TTL_SECONDS:
            return True, deepcopy(cached[1])
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT payload FROM {qualified('app_collections')} WHERE name = %s", (name,))
        row = cur.fetchone()
    if row is None:
        return False, None
    with _LOCK:
        _CACHE[key] = (time.monotonic(), row[0])
    return True, deepcopy(row[0])


def save_collection(name: str, payload: Any) -> None:
    ensure_schema()
    serialized = json.dumps(payload, ensure_ascii=False)
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            INSERT INTO {qualified("app_collections")}(name, payload, updated_at)
            VALUES (%s, %s::jsonb, now())
            ON CONFLICT (name) DO UPDATE
            SET payload = EXCLUDED.payload, updated_at = now()
            """,
            (name, serialized),
        )
    with _LOCK:
        _CACHE[_cache_key(name)] = (time.monotonic(), deepcopy(payload))


def reset_cache() -> None:
    """丢弃集合读缓存。外部直接改库后调用。

    不重置 `_SCHEMA_READY_KEY`：它已经按 `url::schema` 做键，切 schema 会自动失效，
    没必要每次都重跑一遍建表 DDL。
    """
    with _LOCK:
        _CACHE.clear()


def healthcheck() -> dict:
    if not enabled():
        return {"enabled": False, "ok": False, "error": "DATABASE_URL 未配置"}
    try:
        ensure_schema()
        with _connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT current_database(), current_user, count(*) FROM {qualified('app_collections')}")
            database, user, collections = cur.fetchone()
        return {"enabled": True, "ok": True, "database": database, "user": user, "collections": collections}
    except Exception as exc:
        return {"enabled": True, "ok": False, "error": f"{type(exc).__name__}: {exc}"}
