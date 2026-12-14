# -*- coding: utf-8 -*-
"""Team 领域表及索引；事实与执行引用保存在同一个 PostgreSQL schema。"""
from __future__ import annotations

import threading

from core.storage import postgres, records

_LOCK = threading.RLock()
_READY_KEY = None
_SCHEMA_VERSION = 2
_ROLES = "'owner','admin','member','unknown'"
_MEMBERSHIP_STATES = "'joined','left','unconfirmed'"
_INVITATION_STATES = "'not_sent','pending','accepted','revoked','expired','unconfirmed'"
_EXECUTION_STATES = (
    "'none','queued','running','waiting','cancelling','settling','stopping',"
    "'success','partial_success','failed','stopped','cancelled','interrupted',"
    "'deactivated','unsupported'"
)
_JOIN_STAGES = (
    "'queued','manager_verify','state_check','invite','member_auth','accept',"
    "'member_verify','persist','complete'"
)


def _table(name: str) -> str:
    return postgres.qualified(name)


def reset_ready() -> None:
    """切换数据库或 schema 后清除进程内初始化缓存。"""
    global _READY_KEY
    with _LOCK:
        _READY_KEY = None


def _apply(cur) -> None:
    from core.storage.teams import schema_tables, schema_workflow, schema_indexes
    schema_tables.apply(cur)
    schema_workflow.apply(cur)
    schema_indexes.apply(cur)


def init() -> None:
    """串行完成 Team 领域迁移，不连接额外数据库，也不绕过生产保护。"""
    global _READY_KEY
    key = (postgres.database_url(), postgres.schema_name(), _SCHEMA_VERSION)
    with _LOCK:
        if _READY_KEY == key:
            return
        postgres.ensure_schema()
        records.init()
        with postgres.connect() as conn, conn.cursor() as cur:
            records.advisory_xact_lock(conn, f"team-store-schema:{postgres.schema_name()}")
            migrations = _table("team_schema_migrations")
            cur.execute(
                f"CREATE TABLE IF NOT EXISTS {migrations} "
                "(version INTEGER PRIMARY KEY,completed_at TIMESTAMPTZ NOT NULL DEFAULT now())"
            )
            cur.execute(f"SELECT 1 FROM {migrations} WHERE version=%s", (_SCHEMA_VERSION,))
            if cur.fetchone() is None:
                _apply(cur)
                # 旧表不会由 CREATE TABLE IF NOT EXISTS 补列；历史未关联邀请只发送邀请。
                invitations = _table("team_invitations")
                cur.execute(
                    f"ALTER TABLE {invitations} "
                    "ADD COLUMN IF NOT EXISTS invite_only BOOLEAN NOT NULL DEFAULT FALSE"
                )
                cur.execute(f"UPDATE {invitations} SET invite_only=TRUE WHERE account_id IS NULL")
                cur.execute(f"INSERT INTO {migrations}(version) VALUES (%s)", (_SCHEMA_VERSION,))
        _READY_KEY = key


def ensure_schema() -> None:
    """保留明确的领域初始化入口，供启动和只读查询复用。"""
    init()
