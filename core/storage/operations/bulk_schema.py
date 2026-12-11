# -*- coding: utf-8 -*-
"""批量管理增量结构；不迁移或改写注册执行事实。"""

from __future__ import annotations

import re
import threading
from core.storage.operations import store

from . import bulk_schema_guards
from .bulk_schema_ddl import _DDL

_LOCK = threading.RLock()
_READY_KEY = ""


def reset_ready() -> None:
    global _READY_KEY
    _READY_KEY = ""


def init() -> None:
    global _READY_KEY
    store.init()
    key = store.postgres_store.database_url() + "::" + store._schema_name()
    with _LOCK:
        if _READY_KEY == key:
            return
        with store._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (key + ":bulk-schema",))
            ddl = re.sub(r"\b(operation_[a-z_]+)\b", lambda m: store._table(m.group(1)), _DDL)
            for statement in ddl.split(";"):
                if statement.strip():
                    cur.execute(statement)
            cur.execute(
                f"ALTER TABLE {store._table('operation_selections')} ADD COLUMN IF NOT EXISTS preflight_summary JSONB NOT NULL DEFAULT '{{}}'"
            )
            cur.execute(
                f"ALTER TABLE {store._table('operation_selections')} ADD COLUMN IF NOT EXISTS preflight_at TIMESTAMPTZ"
            )
            cur.execute(
                f"ALTER TABLE {store._table('operation_batch_controls')} ADD COLUMN IF NOT EXISTS last_expand_at TIMESTAMPTZ NOT NULL DEFAULT now()"
            )
            cur.execute(
                f"ALTER TABLE {store._table('operation_batch_controls')} ADD COLUMN IF NOT EXISTS is_paused BOOLEAN NOT NULL DEFAULT FALSE"
            )
            command_table = store._table("operation_batch_control_commands")
            cur.execute(
                "SELECT 1 FROM pg_constraint WHERE conname=%s AND conrelid=%s::regclass",
                ("ck_bulk_control_command_action_v2", command_table),
            )
            if not cur.fetchone():
                cur.execute(f"ALTER TABLE {command_table} DROP CONSTRAINT IF EXISTS operation_batch_control_commands_action_check")
                cur.execute(f"ALTER TABLE {command_table} ADD CONSTRAINT ck_bulk_control_command_action_v2 CHECK (action IN ('cancel_not_started','request_stop','pause','resume'))")
            cur.execute(
                f"ALTER TABLE {store._table('operation_batch_target_rounds')} ADD COLUMN IF NOT EXISTS prepare_attempts INTEGER NOT NULL DEFAULT 0"
            )
            for table, column, target in (
                ("operation_batch_controls", "initial_round_id", "operation_batch_rounds"),
                ("operation_selections", "consumed_by_round_id", "operation_batch_rounds"),
                ("operation_selection_targets", "latest_requested_round_id", "operation_batch_rounds"),
                ("operation_selection_targets", "source_target_round_id", "operation_batch_target_rounds"),
                ("operation_batch_rounds", "control_command_id", "operation_batch_control_commands"),
            ):
                name = "fk_bulk_" + column
                cur.execute(
                    "SELECT 1 FROM pg_constraint WHERE conname=%s AND conrelid=%s::regclass",
                    (name, store._table(table)),
                )
                if not cur.fetchone():
                    cur.execute(
                        f"ALTER TABLE {store._table(table)} ADD CONSTRAINT {store._quote(name)} FOREIGN KEY ({column}) REFERENCES {store._table(target)}(id) DEFERRABLE INITIALLY DEFERRED"
                    )
            for table, columns in {
                "operation_selections": ("parameters", "config_snapshot", "error_detail"),
                "operation_selection_targets": (
                    "display_snapshot",
                    "match_evidence",
                    "baseline",
                    "current_contribution",
                ),
                "operation_batch_controls": ("parameters", "config_snapshot", "counts", "metrics"),
                "operation_batch_rounds": ("counts", "metrics"),
                "operation_batch_target_rounds": ("result", "applied_contribution"),
            }.items():
                for column in columns:
                    name = "ck_bulk_" + table.removeprefix("operation_")[:22] + "_" + column
                    cur.execute(
                        "SELECT 1 FROM pg_constraint WHERE conname=%s AND conrelid=%s::regclass",
                        (name, store._table(table)),
                    )
                    if not cur.fetchone():
                        cur.execute(
                            f"ALTER TABLE {store._table(table)} ADD CONSTRAINT {store._quote(name)} CHECK(jsonb_typeof({column})='object')"
                        )
            _install_guards(cur)
            _install_relationships(cur)
            _install_frozen_target_guard(cur)
        _READY_KEY = key


def require_readable() -> None:
    """读取入口只核验结构，不用 GET 触发业务表迁移。"""
    key = store.postgres_store.database_url() + "::" + store._schema_name()
    if _READY_KEY == key:
        return
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT to_regclass(%s)", (store._table("operation_batch_controls"),))
        available = cur.fetchone()
    if not available or next(iter(available.values())) is None:
        from core.storage.operations.bulk_common import BulkError

        raise BulkError("bulk_schema_not_ready", "批量任务结构尚未准备完成，请等待服务初始化。", 503)


def _install_guards(cur) -> None:
    """保留批次的执行引用不能被旧任务清理路径物理删除。"""
    bulk_schema_guards._install_guards(cur, store=store)


def _install_relationships(cur) -> None:
    """数据库直接写入也不能把目标、轮次或执行绑定到另一批。"""
    bulk_schema_guards._install_relationships(cur, store=store)


def _install_frozen_target_guard(cur) -> None:
    """一次语句集合校验固定证据，避免预检批量更新逐行读取选择状态。"""
    bulk_schema_guards._install_frozen_target_guard(cur, store=store)
