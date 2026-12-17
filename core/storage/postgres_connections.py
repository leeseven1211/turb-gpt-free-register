"""连接池借还、等待诊断与截止时间包装；状态由 postgres 门面唯一持有。"""
from __future__ import annotations

import atexit
import os
import time
from contextlib import contextmanager, nullcontext
from core.runtime.request_timing import current_request_timing


def _pool_for(target: str, kwargs: dict):
    """按 (库, 连接参数) 复用连接池。

    行级存储把"一次大写入"换成了"多次小查询"，建连接的成本因此成了大头：
    实测建连接 38ms、真正查询只要 2.4ms。不做池化的话，列表页每渲染一行都要
    重新握手一次 TCP + 认证。
    """
    from psycopg_pool import ConnectionPool
    key = (target, tuple(sorted((k, repr(v)) for k, v in kwargs.items())))
    with owner._POOL_LOCK:
        pool = owner._POOLS.get(key)
        if pool is None:
            pool = ConnectionPool(
                target,
                min_size=1,
                max_size=int(os.getenv("TURB_DB_POOL_MAX") or 24),
                timeout=10.0,
                max_idle=300.0,
                kwargs={"connect_timeout": 5, **kwargs},
                open=True,
            )
            owner._POOLS[key] = pool
    return pool


def _log_connection_delay(message: str, *args) -> None:
    try:
        owner.logger.warning(message, *args)
    except Exception:
        # 日志处理失败不能替换调用方原本收到的数据库结果。
        pass


def _pool_snapshot(pool) -> str:
    """只取当前池的瞬时计数，不清空统计，不输出连接参数或池名。"""
    try:
        stats = pool.get_stats()
        fields = []
        for key in ("pool_size", "pool_max", "pool_available", "requests_waiting"):
            value = stats.get(key)
            if type(value) is int and value >= 0:
                fields.append(f" {key}={value}")
        return "".join(fields)
    except Exception:
        return ""


def _borrow_duration(checked_out: float) -> str:
    """包含归还处理的借用时长。诊断时钟故障不能替换业务异常。"""
    try:
        return f" borrow_ms={(time.monotonic() - checked_out) * 1000:.1f}"
    except Exception:
        return ""


@contextmanager
def _observed_pool_connection(pool, **kwargs):
    from psycopg import Error
    from psycopg_pool import PoolTimeout

    started = time.monotonic()
    request_timing = current_request_timing.get()
    checked_out = None
    snapshot = None
    try:
        with pool.connection(**kwargs) as conn:
            checked_out = time.monotonic()
            if request_timing is not None:
                request_timing.pool_seconds += checked_out - started
            if checked_out - started >= owner._SLOW_CHECKOUT_SECONDS:
                # 归还后可用数和排队数可能已变化，在借到时取样，归还后再记日志。
                snapshot = _pool_snapshot(pool)
            yield conn
    except PoolTimeout:
        if checked_out is None:
            elapsed = time.monotonic() - started
            if request_timing is not None:
                request_timing.pool_seconds += elapsed
            owner._log_connection_delay(
                "数据库连接池等待超时：code=db_pool_checkout_timeout checkout_ms=%.1f pool_sample=timeout%s",
                elapsed * 1000, _pool_snapshot(pool))
        raise
    except Error as exc:
        diagnostic = owner._SQL_WAIT_ERRORS.get(exc.sqlstate)
        if checked_out is not None and diagnostic:
            owner._log_connection_delay(
                "数据库事务异常：code=%s sqlstate=%s checkout_ms=%.1f transaction_ms=%.1f",
                diagnostic, exc.sqlstate, (checked_out - started) * 1000,
                (time.monotonic() - checked_out) * 1000)
        raise
    finally:
        if snapshot is not None:
            owner._log_connection_delay(
                "数据库连接池等待较长：code=db_pool_checkout_slow checkout_ms=%.1f pool_sample=acquired%s%s",
                (checked_out - started) * 1000, snapshot, _borrow_duration(checked_out))


@contextmanager
def _deadline_connection(pool, deadline: float):
    """Bound pool checkout and SQL waits without changing pooled connection keys.

    A driver call already in uninterruptible I/O is still owned by its caller.
    This helper never spawns a detached thread or claims to cancel that call.
    """
    remaining = float(deadline) - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("数据库结算截止时间已到")
    with owner._observed_pool_connection(pool, timeout=remaining) as conn:
        with conn.cursor() as cur:
            owner._apply_deadline(cur, deadline)
        yield owner._DeadlineConnection(conn, deadline)


class _DeadlineConnection:
    """Transparent scope wrapper; each SQL command gets the remaining budget."""
    def __init__(self, connection, deadline):
        self._connection = connection
        self._deadline = deadline

    def __getattr__(self, name):
        return getattr(self._connection, name)

    def cursor(self, *args, **kwargs):
        return owner._DeadlineCursor(self, self._connection.cursor(*args, **kwargs), self._deadline)


def _deadline_pipeline(cursor, args, kwargs):
    """标准参数指令合并两次发送；未知游标及既有执行模式沿用原路。"""
    from psycopg import Connection, Cursor, Pipeline
    from psycopg.pq import PipelineStatus

    if type(cursor) is not Cursor:
        return nullcontext()
    connection = cursor.connection
    params = args[1] if len(args) > 1 else kwargs.get("params")
    if (type(connection) is Connection and not connection.autocommit
            and type(params) in (dict, list, tuple) and len(params) > 0
            and connection.pgconn.pipeline_status == PipelineStatus.OFF and Pipeline.is_supported()):
        return connection.pipeline()
    return nullcontext()


class _DeadlineCursor:
    def __init__(self, connection, cursor, deadline):
        self.connection = connection
        self._cursor = cursor
        self._deadline = deadline

    def __getattr__(self, name):
        return getattr(self._cursor, name)

    def __enter__(self):
        self._cursor.__enter__()
        return self

    def __exit__(self, *args):
        return self._cursor.__exit__(*args)

    def __iter__(self):
        return iter(self._cursor)

    def execute(self, *args, **kwargs):
        with _deadline_pipeline(self._cursor, args, kwargs):
            owner._apply_deadline(self._cursor, self._deadline)
            self._cursor.execute(*args, **kwargs)
        return self

    def executemany(self, *args, **kwargs):
        owner._apply_deadline(self._cursor, self._deadline)
        self._cursor.executemany(*args, **kwargs)
        return self


def _apply_deadline(cur, deadline: float) -> None:
    remaining = float(deadline) - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("数据库结算截止时间已到")
    milliseconds = max(1, int(remaining * 1000))
    cur.execute(
        "SELECT set_config('statement_timeout', %s, true), "
        "set_config('lock_timeout', %s, true)",
        (str(milliseconds), str(milliseconds)),
    )


@atexit.register
def close_pools() -> None:
    """关闭所有连接池。测试销毁临时 schema、或进程退出前调用。"""
    with owner._POOL_LOCK:
        for pool in owner._POOLS.values():
            try:
                pool.close()
            except Exception:
                pass
        owner._POOLS.clear()


# 定义先完成，再绑定唯一门面，支持辅助模块首次导入。
import core.storage.postgres as owner
