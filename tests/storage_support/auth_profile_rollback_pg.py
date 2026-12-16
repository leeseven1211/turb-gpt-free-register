"""配置回退真实 PostgreSQL 多连接并发验证的隔离支撑模块（不暴露原始连接）。"""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import threading
import time
from typing import Any, Callable
from unittest.mock import patch

from cryptography.fernet import Fernet
import psycopg

import config as config_package
from config import env_loader, runtime, schema as config_schema
from core.storage import postgres, runtime_config as store
from tests.storage_support.isolation import require_isolated
from tests.storage_support.orm_runtime import sql_mentions_relation

_VALUES_FAULT_STATE = threading.local()


class _FailNextValuesInsertCursor(psycopg.Cursor):
    def execute(self, query, *args, **kwargs):
        if getattr(_VALUES_FAULT_STATE, "armed", False):
            statement = str(query)
            values_table = postgres.qualified("runtime_config_values")
            if statement.lstrip().upper().startswith("INSERT") and sql_mentions_relation(statement, values_table):
                _VALUES_FAULT_STATE.armed = False
                raise RuntimeError("injected_pg_values_insert_failure")
        return super().execute(query, *args, **kwargs)


@contextmanager
def isolated_active_runtime_config(initial_values: dict[str, str]):
    """在当前隔离 test_* schema 激活真实配置表并使用临时启动文件，不替换生产事务仓储。"""
    schema_name = require_isolated()
    db_url = postgres.database_url()
    key = Fernet.generate_key().decode("ascii")
    old_environ = dict(os.environ)
    old_loaded = env_loader._LOADED
    old_config_state = config_package.capture_reload_state()
    old_published = config_schema._PUBLISHED_SNAPSHOT
    try:
        with TemporaryDirectory() as directory:
            env_path = Path(directory) / ".env"
            env_path.write_text(
                f'DATABASE_URL="{db_url}"\n'
                f'TURB_DB_SCHEMA="{schema_name}"\n'
                f'TURB_CONFIG_ENCRYPTION_KEY="{key}"\n'
                'WEBUI_AUTH_CODE="isolated-rollback-test"\n',
                encoding="utf-8",
            )
            os.environ["DATABASE_URL"] = db_url
            os.environ["TURB_DB_SCHEMA"] = schema_name
            os.environ["TURB_CONFIG_ENCRYPTION_KEY"] = key
            os.environ["PYTHON_DOTENV_DISABLED"] = "0"
            os.environ.pop("TURB_BOOTSTRAP_ENV_FILE", None)
            with patch.object(env_loader, "_ENV_PATH", env_path):
                store.write_values(dict(initial_values), activate=True, source="test")
                runtime.reset_cache()
                env_loader.load_env(override=True)
                config_package.reload_all()
                if not runtime.database_enabled():
                    raise RuntimeError("隔离配置库未能通过真实连接激活")
                yield env_path
    finally:
        runtime.reset_cache()
        env_loader._LOADED = old_loaded
        env_loader.restore_environment(old_environ, dict(os.environ))
        config_package.restore_reload_state(old_config_state)
        config_schema._PUBLISHED_SNAPSHOT = old_published


def read_persisted_state() -> dict[str, Any]:
    """用独立 PostgreSQL 连接只读核对配置元数据、历史表版本序列及当前解密配置。"""
    require_isolated()
    meta_table = postgres.qualified("runtime_config_meta")
    history_table = postgres.qualified("runtime_config_history")
    with postgres.connect() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT active, revision FROM {meta_table} WHERE id = 1")
            meta_row = cur.fetchone()
            cur.execute(f"SELECT revision, key, source FROM {history_table} ORDER BY revision, key")
            history_rows = [
                {"revision": int(row[0]), "key": str(row[1]), "source": str(row[2])}
                for row in cur.fetchall()
            ]
        values, snapshot_rev = store.read_snapshot(conn=conn)
    return {
        "active": bool(meta_row[0]) if meta_row else False,
        "revision": int(meta_row[1]) if meta_row else 0,
        "snapshot_revision": int(snapshot_rev),
        "history_count": len(history_rows),
        "history_revisions": [item["revision"] for item in history_rows],
        "history": history_rows,
        "values": values or {},
    }


def _wait_for_advisory_waiter(holder_pid: int, *, timeout: float = 5.0) -> bool:
    require_isolated()
    sql = """
        SELECT EXISTS (
            SELECT 1
            FROM pg_locks AS holder
            JOIN pg_locks AS waiter
              ON waiter.locktype = 'advisory'
             AND waiter.database IS NOT DISTINCT FROM holder.database
             AND waiter.classid = holder.classid
             AND waiter.objid = holder.objid
             AND waiter.objsubid = holder.objsubid
             AND waiter.pid <> holder.pid
            WHERE holder.locktype = 'advisory'
              AND holder.pid = %s
              AND holder.granted IS TRUE
              AND waiter.granted IS FALSE
        )
    """
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute(sql, (holder_pid,))
            if bool(cur.fetchone()[0]):
                return True
        time.sleep(0.02)
    return False


def run_contended_pg_commit(first_updates: dict[str, str], second_action: Callable[[], Any]) -> dict[str, Any]:
    """用两条真实 PG 连接协调锁竞争与等待，观测 pg_locks 阻塞后放行先提交者。"""
    require_isolated()
    lock_held = threading.Event()
    release_commit = threading.Event()
    second_done = threading.Event()
    holder_pid: dict[str, int] = {}
    first_state: dict[str, Any] = {"changed": [], "error": None}
    second_state: dict[str, Any] = {"result": None, "error": None}

    def holder_worker() -> None:
        try:
            with store.transaction() as conn1:
                with conn1.cursor() as cur:
                    cur.execute("SELECT pg_backend_pid()")
                    holder_pid["pid"] = int(cur.fetchone()[0])
                lock_held.set()
                if not release_commit.wait(6.0):
                    raise TimeoutError("PG 锁持有线程等待放行超时")
                first_state["changed"] = store.write_values(
                    dict(first_updates), conn=conn1, source="competing_writer",
                )
        except BaseException as exc:
            first_state["error"] = {"type": type(exc).__name__, "message": str(exc)}
            lock_held.set()

    def contender_worker() -> None:
        try:
            if not lock_held.wait(6.0):
                raise TimeoutError("竞争线程等待持锁信号超时")
            second_state["result"] = second_action()
        except BaseException as exc:
            second_state["error"] = {"type": type(exc).__name__, "message": str(exc)}
        finally:
            second_done.set()

    t_holder = threading.Thread(target=holder_worker, daemon=True)
    t_contender = threading.Thread(target=contender_worker, daemon=True)
    t_holder.start()
    try:
        if not lock_held.wait(6.0) or "pid" not in holder_pid:
            raise AssertionError(f"持锁线程未进入事务：{first_state['error']}")
        t_contender.start()
        waiter_observed = _wait_for_advisory_waiter(holder_pid["pid"], timeout=5.0)
        second_was_blocked = waiter_observed and (not second_done.is_set())
    finally:
        release_commit.set()
    t_holder.join(timeout=8.0)
    t_contender.join(timeout=8.0)
    if first_state["error"] is not None:
        raise AssertionError(f"持锁线程执行失败：{first_state['error']}")
    return {
        "waiter_observed": waiter_observed,
        "second_was_blocked": second_was_blocked,
        "first_changed": list(first_state["changed"]),
        "second_result": second_state["result"],
        "second_error": second_state["error"],
        "db_after": read_persisted_state(),
    }


@contextmanager
def fail_next_values_insert():
    """拦截下一次真实 PostgreSQL runtime_config_values 插入并抛错，验证整笔事务回滚。"""
    require_isolated()
    original_connect = postgres.connect
    _VALUES_FAULT_STATE.armed = True

    def wrapped_connect(*args, **kwargs):
        kwargs.setdefault("cursor_factory", _FailNextValuesInsertCursor)
        return original_connect(*args, **kwargs)

    with patch.object(postgres, "connect", side_effect=wrapped_connect):
        try:
            yield
        finally:
            _VALUES_FAULT_STATE.armed = False
