"""事务提交后唤醒本库、本 schema 的 Team 维护线程。队列表始终是事实来源。"""
from __future__ import annotations

import hashlib
import logging

from psycopg import Error, sql

from core.storage import postgres

logger = logging.getLogger(__name__)


def channel() -> str:
    suffix = hashlib.sha256(postgres.schema_name().encode()).hexdigest()[:24]
    return f"turb_team_{suffix}"


def signal_change(conn) -> None:
    """不携带业务数据，同事务中的多个相同通知由 PostgreSQL 合并。"""
    try:
        with conn.transaction(), conn.cursor() as cur:
            cur.execute("SELECT pg_notify(%s, '')", (channel(),))
    except Error as exc:
        # 保存点只回滚通知语句。若连接本身断开，外层事务仍会正常报错。
        logger.warning("Team 唤醒暂不可用，将定时核对，类型=%s", type(exc).__name__)


def listen():
    connection = postgres.connect_dedicated()
    try:
        connection.execute("SET application_name = 'turb-team-maintenance'")
        connection.execute(sql.SQL('LISTEN {}').format(sql.Identifier(channel())))
    except BaseException:
        connection.close()
        raise
    return connection


def next_delay(kinds, *, ceiling: float) -> float:
    """只读未完成事件，按数据库时间计算最近一次重试或过期租约的剩余等待。"""
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"""
            SELECT EXTRACT(EPOCH FROM (MIN(CASE WHEN status='processing' THEN lease_until
                ELSE available_at END) - clock_timestamp()))
            FROM {postgres.qualified('team_outbox')}
            WHERE status IN ('pending', 'processing') AND kind = ANY(%s::text[])
        """, (list(kinds),))
        delay = cur.fetchone()[0]
    return ceiling if delay is None else max(0.1, min(ceiling, float(delay)))
